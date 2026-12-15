using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rough check of the rule layers for decisions in UI code. In a tracked file of a UI project, a condition fails
/// when it reads a member of a type of presentation: the condition of an if statement, a conditional expression or a
/// loop, the expression and case labels of a switch statement, the expression, patterns and when clauses of a switch
/// expression, a pattern test, and the body of a lambda that returns a bool, so a condition inside a lambda counts as
/// well. A read that lies in several of these counts once, for the innermost. A line of
/// <see cref="ExceptionsFile"/> excuses a read whose reading is drawing and never a decision, or every read in one
/// accepted member of one file. A line of that file that has neither form fails.
/// </summary>
internal static class UiConditions {
    /// <summary>
    /// The file of the exceptions, relative to the root of the repo, where the tool runs.
    /// </summary>
    private const string ExceptionsFile = ".github/checks/csharp-rules/ui-condition-exceptions.txt";

    /// <summary>
    /// The first word of a line that excuses a member whose reading is drawing.
    /// </summary>
    private const string DrawingLine = "drawing";

    /// <summary>
    /// The first word of a line that excuses one accepted member of one file.
    /// </summary>
    private const string PlaceLine = "place";

    /// <summary>
    /// The start of a comment line of the exceptions file.
    /// </summary>
    private const string CommentStart = "#";

    /// <summary>
    /// What separates what a line of the exceptions file excuses from its reason.
    /// </summary>
    private const string ReasonSeparator = ": ";

    /// <summary>
    /// The kind of the expression and the case labels of a switch statement.
    /// </summary>
    private const string SwitchStatement = "switch statement";

    /// <summary>
    /// The kind of the expression, patterns and when clauses of a switch expression.
    /// </summary>
    private const string SwitchExpression = "switch expression";

    /// <summary>
    /// The kind of the condition of a while, do or for loop.
    /// </summary>
    private const string LoopCondition = "loop condition";

    /// <summary>
    /// The kind of an is expression.
    /// </summary>
    private const string PatternTest = "pattern test";

    /// <summary>
    /// Yields each line of the exceptions file that is no comment, and whether it has one of the two forms. Yields
    /// each read of a member of the presentation assembly named <paramref name="presentation"/> in a condition of the
    /// UI files once, with its file and line, the kind of the condition, the member that holds it and the member it
    /// reads, and whether a line of the exceptions file excuses it.
    /// </summary>
    public static IEnumerable<Verdict> Check(IEnumerable<TrackedTree> files, string presentation) {
        List<(string Location, string[] Excused, bool Ok)> lines = File.ReadAllLines(ExceptionsFile)
            .Select((text, index) => (Number: index + 1, Text: text.Trim()))
            .Where(line => line.Text.Length > 0 && !line.Text.StartsWith(CommentStart, StringComparison.Ordinal))
            .Select(line => ExceptionLine($"{ExceptionsFile}({line.Number}): {line.Text}", line.Text))
            .ToList();
        HashSet<string> drawing = Excused(lines, DrawingLine);
        HashSet<string> places = Excused(lines, PlaceLine);
        List<Verdict> reads = files
            .SelectMany(file => Reads(file.Model, presentation)
                .Select(read => ($"{Lines.Location(read.Name)}: the {read.Kind} in {read.Holder} reads {read.Member}",
                    drawing.Overlaps(read.DrawingNames) || places.Contains($"{file.Tree.FilePath} {read.Holder}"))))
            .Distinct()
            .ToList();
        Console.WriteLine($"{reads.Count} reads of a member of presentation in a condition of the UI files, "
            + $"{reads.Count(read => read.Ok)} of them excused.");
        return [.. lines.Select(line => (line.Location, line.Ok)), .. reads];
    }

    /// <summary>
    /// What a line of the exceptions file excuses, its first word followed by the names it gives, and whether it is
    /// "drawing Type.Member: reason", "drawing Type: reason" or "place file Type.Member: reason".
    /// </summary>
    private static (string Location, string[] Excused, bool Ok) ExceptionLine(string location, string text) {
        int separator = text.IndexOf(ReasonSeparator, StringComparison.Ordinal);
        string[] excused = separator > 0 ? text[..separator].Split(' ', StringSplitOptions.RemoveEmptyEntries) : [];
        bool ok = text[(separator + ReasonSeparator.Length)..].Trim().Length > 0
            && excused is [DrawingLine, _] or [PlaceLine, _, _];
        return ($"{location} is not \"{DrawingLine} <Type or Type.Member>: <reason>\" "
            + $"or \"{PlaceLine} <file> <Type.Member>: <reason>\"", excused, ok);
    }

    /// <summary>
    /// The names that the well-formed lines with the first word <paramref name="kind"/> give, a place as its file and
    /// member with a space between them.
    /// </summary>
    private static HashSet<string> Excused(IEnumerable<(string Location, string[] Excused, bool Ok)> lines,
        string kind) => lines.Where(line => line.Ok && line.Excused[0] == kind)
        .Select(line => string.Join(" ", line.Excused.Skip(1)))
        .ToHashSet();

    /// <summary>
    /// Each name in a condition of the tree that resolves to a field, property, method or event that a type of the
    /// presentation assembly declares, with the innermost condition it lies in. Of two conditions with the same span,
    /// such as an if statement's condition that is a pattern test, the one that the tree holds deeper counts.
    /// </summary>
    private static IEnumerable<Read> Reads(SemanticModel model, string presentation) => model.SyntaxTree.GetRoot()
        .DescendantNodes()
        .SelectMany(node => ConditionParts(model, node))
        .SelectMany(part => part.Part.DescendantNodesAndSelf().OfType<SimpleNameSyntax>()
            .Select(name => (Part: part, Name: name, Member: Symbols.Resolved(model.GetSymbolInfo(name)))))
        .Where(read => read.Member is IFieldSymbol or IPropertySymbol or IMethodSymbol or IEventSymbol
            && read.Member.ContainingType?.ContainingAssembly?.Name == presentation)
        .GroupBy(read => read.Name.Span)
        .Select(group => group.Reverse().MinBy(read => read.Part.Part.Span.Length))
        .Select(read => new Read(read.Name, read.Part.Kind, Holder(model, read.Name), read.Member!));

    /// <summary>
    /// The parts of the node that are conditions, each with its kind, or none when the node holds no condition.
    /// </summary>
    private static IEnumerable<(SyntaxNode Part, string Kind)> ConditionParts(SemanticModel model, SyntaxNode node) =>
        node switch {
            IfStatementSyntax statement => [(statement.Condition, "if condition")],
            ConditionalExpressionSyntax expression => [(expression.Condition, "conditional expression")],
            SwitchStatementSyntax statement => [
                (statement.Expression, SwitchStatement),
                .. statement.Sections.SelectMany(section => section.Labels)
                    .Select(label => ((SyntaxNode)label, SwitchStatement)),
            ],
            SwitchExpressionSyntax expression => [
                (expression.GoverningExpression, SwitchExpression),
                .. expression.Arms.SelectMany(ArmConditions).Select(part => (part, SwitchExpression)),
            ],
            WhileStatementSyntax statement => [(statement.Condition, LoopCondition)],
            DoStatementSyntax statement => [(statement.Condition, LoopCondition)],
            ForStatementSyntax { Condition: { } condition } => [(condition, LoopCondition)],
            IsPatternExpressionSyntax test => [(test, PatternTest)],
            BinaryExpressionSyntax test when test.IsKind(SyntaxKind.IsExpression) => [(test, PatternTest)],
            LambdaExpressionSyntax lambda when ReturnsBool(model, lambda) =>
                [(lambda.Body, "lambda that returns a bool")],
            _ => [],
        };

    /// <summary>
    /// The pattern of a switch expression's arm, and its when clause if it has one.
    /// </summary>
    private static IEnumerable<SyntaxNode> ArmConditions(SwitchExpressionArmSyntax arm) {
        SyntaxNode?[] parts = [arm.Pattern, arm.WhenClause];
        return parts.OfType<SyntaxNode>();
    }

    /// <summary>
    /// True when the lambda becomes a delegate that returns a bool.
    /// </summary>
    private static bool ReturnsBool(SemanticModel model, LambdaExpressionSyntax lambda) =>
        model.GetTypeInfo(lambda).ConvertedType is INamedTypeSymbol {
            DelegateInvokeMethod.ReturnType.SpecialType: SpecialType.System_Boolean,
        };

    /// <summary>
    /// The member of a type that holds the node, as "Type.Member", with the type's name for a constructor. A lambda
    /// or local function counts as the member it lies in, and an accessor as its property or event.
    /// </summary>
    private static string Holder(SemanticModel model, SyntaxNode node) {
        ISymbol? symbol = model.GetEnclosingSymbol(node.SpanStart);

        while (symbol is IMethodSymbol { MethodKind: MethodKind.AnonymousFunction or MethodKind.LocalFunction }) {
            symbol = symbol.ContainingSymbol;
        }

        symbol = symbol is IMethodSymbol { AssociatedSymbol: { } associated } ? associated : symbol;
        string name = symbol is IMethodSymbol { MethodKind: MethodKind.Constructor or MethodKind.StaticConstructor }
            ? symbol.ContainingType.Name
            : symbol?.Name ?? "";
        return $"{symbol?.ContainingType?.Name}.{name}";
    }

    /// <summary>
    /// A read of a member of presentation in a condition of UI code.
    /// </summary>
    /// <param name="Name">The name that reads the member.</param>
    /// <param name="Kind">The kind of the innermost condition that holds the name.</param>
    /// <param name="Holder">The member of a type of UI code that holds the condition, as "Type.Member".</param>
    /// <param name="Symbol">The member that the name reads.</param>
    private sealed record Read(SimpleNameSyntax Name, string Kind, string Holder, ISymbol Symbol) {
        /// <summary>
        /// The member that the name reads, as "Type.Member" with the name of the type that declares it.
        /// </summary>
        public string Member => $"{Symbol.ContainingType.Name}.{Symbol.Name}";

        /// <summary>
        /// The names under which a drawing line excuses the read: the member, the type that declares it and the type
        /// of its value, a nullable value type as the type it wraps.
        /// </summary>
        public IEnumerable<string> DrawingNames => [Member, Symbol.ContainingType.Name, ValueType(Symbol)];

        /// <summary>
        /// The name of the type of the member's value, a nullable value type as the type it wraps.
        /// </summary>
        private static string ValueType(ISymbol member) {
            ITypeSymbol value = member switch {
                IFieldSymbol field => field.Type,
                IPropertySymbol property => property.Type,
                IEventSymbol handler => handler.Type,
                _ => ((IMethodSymbol)member).ReturnType,
            };
            return value is INamedTypeSymbol { OriginalDefinition.SpecialType: SpecialType.System_Nullable_T } nullable
                ? nullable.TypeArguments[0].Name
                : value.Name;
        }
    }
}