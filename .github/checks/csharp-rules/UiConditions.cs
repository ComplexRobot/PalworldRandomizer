using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rough check of the rule layers for decisions in UI code. In a tracked file of a UI project, a condition fails
/// when it reads a member of a type of presentation: the condition of an if statement, a conditional expression or a
/// loop, the expression and case labels of a switch statement, the expression, patterns and when clauses of a switch
/// expression, a pattern test, the where clause of a query, the filter of a catch clause, and the body of a lambda,
/// method, local function, operator or getter that returns a bool, so a condition moved into a helper counts as well.
/// A read that lies in several of these counts once, for the innermost. A line of
/// <see cref="ExceptionsFile"/> excuses a read whose reading is drawing and never a decision, or every read in one
/// accepted member of one file. A line of that file fails when it has neither form, and when it excuses no read, so
/// that a line goes once the code it excused has gone.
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
    /// The kind of the body of a method, local function, operator or getter that returns a bool.
    /// </summary>
    private const string BoolMember = "member that returns a bool";

    /// <summary>
    /// Yields each line of the exceptions file that is no comment, and whether it has one of the two forms, and each
    /// well-formed line again, and whether it excuses a read. Yields each read of a member of the presentation
    /// assembly named <paramref name="presentation"/> in a condition of the UI files once, with its file and line, the
    /// kind of the condition, the member that holds it and the member it reads, and whether a line of the exceptions
    /// file excuses it.
    /// </summary>
    public static IEnumerable<Verdict> Check(IEnumerable<TrackedTree> files, string presentation) {
        List<(string Location, string Key, bool WellFormed)> lines = File.ReadAllLines(ExceptionsFile)
            .Select((text, index) => (Number: index + 1, Text: text.Trim()))
            .Where(line => line.Text.Length > 0 && !line.Text.StartsWith(CommentStart, StringComparison.Ordinal))
            .Select(line => ExceptionLine($"{ExceptionsFile}({line.Number}): {line.Text}", line.Text))
            .ToList();
        HashSet<string> keys = lines.Where(line => line.WellFormed).Select(line => line.Key).ToHashSet();
        List<(string Location, string[] Keys)> reads = files
            .SelectMany(file => Reads(file.Model, presentation)
                .Select(read => (
                    Location: $"{Lines.Location(read.Name)}: the {read.Kind} in {read.Holder} reads {read.Member}",
                    Keys: ExcusingKeys(file.Tree.FilePath, read))))
            .DistinctBy(read => read.Location)
            .ToList();
        HashSet<string> used = reads.SelectMany(read => read.Keys).ToHashSet();
        List<Verdict> readVerdicts = reads.Select(read => (read.Location, read.Keys.Any(keys.Contains))).ToList();
        Console.WriteLine($"{readVerdicts.Count} reads of a member of presentation in a condition of the UI files, "
            + $"{readVerdicts.Count(read => read.Ok)} of them excused.");
        return [
            .. lines.Select(line => ($"{line.Location} is not \"{DrawingLine} <Type or Type.Member>: <reason>\" "
                + $"or \"{PlaceLine} <file> <Type.Member>: <reason>\"", line.WellFormed)),
            .. lines.Where(line => line.WellFormed)
                .Select(line => ($"{line.Location} excuses no condition of the UI files", used.Contains(line.Key))),
            .. readVerdicts,
        ];
    }

    /// <summary>
    /// What a line of the exceptions file excuses, as its first word followed by the names it gives with a space
    /// between each, and whether it is "drawing Type.Member: reason", "drawing Type: reason" or
    /// "place file Type.Member: reason".
    /// </summary>
    private static (string Location, string Key, bool WellFormed) ExceptionLine(string location, string text) {
        int separator = text.IndexOf(ReasonSeparator, StringComparison.Ordinal);
        string[] excused = separator > 0 ? text[..separator].Split(' ', StringSplitOptions.RemoveEmptyEntries) : [];
        bool wellFormed = text[(separator + ReasonSeparator.Length)..].Trim().Length > 0
            && excused is [DrawingLine, _] or [PlaceLine, _, _];
        return (location, string.Join(" ", excused), wellFormed);
    }

    /// <summary>
    /// What a line of the exceptions file that excuses the read in <paramref name="file"/> gives before its reason: a
    /// drawing line with one of the read's drawing names, or a place line with the file and the member that holds the
    /// read.
    /// </summary>
    private static string[] ExcusingKeys(string file, Read read) =>
        [.. read.DrawingNames.Select(name => $"{DrawingLine} {name}"), $"{PlaceLine} {file} {read.Holder}"];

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
            WhereClauseSyntax clause => [(clause.Condition, "where clause")],
            CatchFilterClauseSyntax filter => [(filter.FilterExpression, "catch filter")],
            BaseMethodDeclarationSyntax or LocalFunctionStatementSyntax or AccessorDeclarationSyntax
                when model.GetDeclaredSymbol(node) is IMethodSymbol method && IsBool(method.ReturnType) =>
                Bodies(node).Select(body => (body, BoolMember)),
            ArrowExpressionClauseSyntax { Parent: BasePropertyDeclarationSyntax property } body
                when model.GetDeclaredSymbol(property) is IPropertySymbol value && IsBool(value.Type) =>
                [(body, BoolMember)],
            _ => [],
        };

    /// <summary>
    /// The block body and the expression body of a method, local function, operator or accessor, whichever it has.
    /// </summary>
    private static IEnumerable<SyntaxNode> Bodies(SyntaxNode declaration) =>
        declaration.ChildNodes().Where(child => child is BlockSyntax or ArrowExpressionClauseSyntax);

    /// <summary>
    /// True when the type is bool.
    /// </summary>
    private static bool IsBool(ITypeSymbol type) => type.SpecialType == SpecialType.System_Boolean;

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