global using SuppressionPlace = (string File, int Position);
global using FoundSuppression = (int Position, string Id, string Text);
using System.Text.RegularExpressions;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The source suppressions of a file as one compile parsed it, and the suppression that the compiler credits
/// with a result it reports as suppressed, by the compiler's own rules. An active #pragma warning disable
/// suppresses each ID it lists, a number as the compiler warning CS with four digits, from the end of the
/// directive up to the next active #pragma warning directive that lists the ID or lists none. Of two disables
/// of one ID, the later one suppresses what follows it. A SuppressMessage or UnconditionalSuppressMessage
/// attribute, under any name or alias that binds to it, suppresses the ID before the first colon of its second
/// argument, compared by case, in the declarations of the symbol it belongs to. Walking out from the reported
/// span, the compiler takes the first declared symbol, other than a local, that has such an attribute for the
/// ID, and of two attributes with the ID on one symbol the first.
/// </summary>
internal static class SourceSuppressions {
    /// <summary>
    /// The metadata names of the attribute types whose attributes suppress a result in the declarations they
    /// belong to.
    /// </summary>
    private static readonly string[] _attributeTypes = [
        "System.Diagnostics.CodeAnalysis.SuppressMessageAttribute",
        "System.Diagnostics.CodeAnalysis.UnconditionalSuppressMessageAttribute",
    ];

    /// <summary>
    /// A line of code that a build does not compile and that reads like a pragma that disables a warning or like a
    /// SuppressMessage attribute.
    /// </summary>
    private static readonly Regex _inactiveSuppression = new(@"^\s*#\s*pragma\s+warning\s+disable\b|SuppressMessage");

    /// <summary>
    /// The prefix of the ID of a compiler warning that a pragma names by its number.
    /// </summary>
    private const string _compilerPrefix = "CS";

    /// <summary>
    /// The character that ends the ID in the check ID of a SuppressMessage attribute.
    /// </summary>
    private const char _checkIdSeparator = ':';

    /// <summary>
    /// The suppressions of the tree, each with the position of the ID in a pragma or of the attribute, its ID and
    /// its text: one for each ID that an active #pragma warning disable lists, and one for each SuppressMessage
    /// attribute of a form the check judges.
    /// </summary>
    public static IEnumerable<FoundSuppression> Find(SemanticModel model) => [
        .. Pragmas(model.SyntaxTree)
            .Where(Disables)
            .SelectMany(static directive => directive.ErrorCodes)
            .Select(static code => (code.SpanStart, Id: Id(code)))
            .Where(static code => code.Id.Length > 0)
            .Select(static code => (code.SpanStart, code.Id, $"#pragma warning disable {code.Id}")),
        .. Attributes(model)
            .Where(attribute => AttributeProblem(model, attribute).Length == 0)
            .Select(attribute => (attribute.SpanStart, Id: AttributeId(model, attribute), attribute.Name))
            .Select(static attribute =>
                (attribute.SpanStart, attribute.Id, $"[{attribute.Name}] for {attribute.Id}")),
    ];

    /// <summary>
    /// The failures of the forms in the tree that the check cannot judge: a #pragma warning disable without an ID, a
    /// #pragma warning directive or an ID in it that the compiler ignores, a #line directive, which moves the places
    /// the compiler reports, and a SuppressMessage attribute that does not bind, that applies to the assembly or the
    /// module, that sits on a lambda or its parameter, or whose ID is not a constant string in the second place.
    /// </summary>
    public static IEnumerable<Verdict> Unsupported(SemanticModel model) {
        IEnumerable<(SyntaxNode Node, string Problem)> problems = [
            .. ActiveDirectives(model.SyntaxTree)
                .OfType<PragmaWarningDirectiveTriviaSyntax>()
                .Where(IsIgnored)
                .Select(static directive => (directive, "a #pragma warning directive the compiler ignores")),
            .. Pragmas(model.SyntaxTree)
                .Where(static directive => directive.ErrorCodes.Count == 0 && Disables(directive))
                .Select(static directive => (directive, "a #pragma warning disable of every warning")),
            .. Pragmas(model.SyntaxTree)
                .SelectMany(static directive => directive.ErrorCodes)
                .Where(static code => Id(code).Length == 0)
                .Select(static code => (code, $"the ID {code}, which the compiler ignores")),
            .. ActiveDirectives(model.SyntaxTree)
                .Where(static directive =>
                    directive.Kind() is SyntaxKind.LineDirectiveTrivia or SyntaxKind.LineSpanDirectiveTrivia)
                .Select(static directive => (directive, "a #line directive, which moves reported places")),
            .. Attributes(model)
                .Select(attribute => (attribute, Problem: AttributeProblem(model, attribute)))
                .Where(static attribute => attribute.Problem.Length > 0),
        ];
        return problems.Select(static problem =>
            ($"{Lines.Location(problem.Node)}: {problem.Problem}, a form the check cannot judge", false));
    }

    /// <summary>
    /// The lines, counted from 1, of the code in the tree that the build does not compile and that read like a pragma
    /// that disables a warning or like a SuppressMessage attribute: the #pragma warning disable directives in a branch
    /// of #if that the parse options drop, which the parser keeps as inactive directives, and the lines of disabled
    /// text that read so.
    /// </summary>
    public static IEnumerable<int> InactiveLines(SyntaxTree tree) {
        SourceText text = tree.GetText();
        return tree.GetRoot().DescendantTrivia()
            .Where(static trivia => trivia.IsKind(SyntaxKind.DisabledTextTrivia))
            .Select(trivia => text.Lines.GetLinePositionSpan(trivia.Span))
            .SelectMany(static span => Enumerable.Range(span.Start.Line, span.End.Line - span.Start.Line + 1))
            .Where(line => _inactiveSuppression.IsMatch(text.Lines[line].ToString()))
            .Select(static line => line + 1)
            .Concat(tree.GetRoot().DescendantNodes(descendIntoTrivia: true)
                .OfType<PragmaWarningDirectiveTriviaSyntax>()
                .Where(static directive => !directive.IsActive && Disables(directive))
                .Select(directive => Lines.Line(tree, directive.Span)));
    }

    /// <summary>
    /// The position of the ID in the #pragma warning disable that suppresses the ID at the position of the tree, or
    /// null when the last active #pragma warning directive before it that lists the ID or lists none does not disable
    /// the ID.
    /// </summary>
    public static int? PragmaOwner(SyntaxTree tree, string id, int position) => Pragmas(tree)
        .Where(directive => directive.Span.End <= position)
        .SelectMany(directive => Changes(directive, id))
        .LastOrDefault();

    /// <summary>
    /// The file and position of the SuppressMessage attribute that suppresses the ID in the span of the model's tree,
    /// or null when none does.
    /// </summary>
    public static SuppressionPlace? AttributeOwner(SemanticModel model, TextSpan span, string id) {
        SyntaxNode root = model.SyntaxTree.GetRoot();
        return root.FullSpan.Contains(span)
            ? root.FindNode(span, getInnermostNodeForTie: true).AncestorsAndSelf()
                .SelectMany(node => DeclaredSymbols(model, node))
                .Where(static symbol => symbol.IsDefinition && symbol.Kind != SymbolKind.Local)
                .Select(symbol => FirstAttribute(symbol, id))
                .FirstOrDefault(static owner => owner != null)
            : null;
    }

    /// <summary>
    /// What the directive does to the ID: for each time it lists the ID, the position of that ID when the directive
    /// disables it and null when it restores or enables it, and null once when it lists no ID, which resets every ID.
    /// </summary>
    private static IEnumerable<int?> Changes(PragmaWarningDirectiveTriviaSyntax directive, string id) {
        bool disables = Disables(directive);
        return directive.ErrorCodes.Count == 0
            ? [null]
            : [
                .. directive.ErrorCodes
                    .Where(code => Id(code) == id)
                    .Select(code => disables ? code.SpanStart : (int?)null),
            ];
    }

    /// <summary>
    /// The active #pragma warning directives of the tree that the compiler reads, in the order of the source.
    /// </summary>
    private static IEnumerable<PragmaWarningDirectiveTriviaSyntax> Pragmas(SyntaxTree tree) => ActiveDirectives(tree)
        .OfType<PragmaWarningDirectiveTriviaSyntax>()
        .Where(static directive => !IsIgnored(directive));

    /// <summary>
    /// True when the #pragma warning directive lacks its warning keyword or its disable or restore keyword, so that the
    /// compiler ignores it.
    /// </summary>
    private static bool IsIgnored(PragmaWarningDirectiveTriviaSyntax directive) =>
        directive.DisableOrRestoreKeyword.IsMissing || directive.WarningKeyword.IsMissing;

    /// <summary>
    /// True when the #pragma warning directive disables the warnings it lists, and false when it restores or enables
    /// them.
    /// </summary>
    private static bool Disables(PragmaWarningDirectiveTriviaSyntax directive) =>
        directive.DisableOrRestoreKeyword.IsKind(SyntaxKind.DisableKeyword);

    /// <summary>
    /// The directives of the tree in the branches of #if that the parse options keep, in the order of the source.
    /// </summary>
    private static IEnumerable<DirectiveTriviaSyntax> ActiveDirectives(SyntaxTree tree) => tree.GetRoot()
        .DescendantNodes(descendIntoTrivia: true)
        .OfType<DirectiveTriviaSyntax>()
        .Where(static directive => directive.IsActive);

    /// <summary>
    /// The ID that the compiler reads from an error code of a #pragma warning directive: CS and four digits for a
    /// number, the name for a name, and the empty text for a code that the compiler ignores.
    /// </summary>
    private static string Id(ExpressionSyntax code) => code switch {
        _ when code.IsMissing || code.ContainsDiagnostics => "",
        LiteralExpressionSyntax { Token.Value: int number } => $"{_compilerPrefix}{number:D4}",
        IdentifierNameSyntax name => name.Identifier.ValueText,
        _ => "",
    };

    /// <summary>
    /// The attributes of the model's tree that bind to a SuppressMessage attribute type, or whose candidates do when
    /// they do not bind.
    /// </summary>
    private static IEnumerable<AttributeSyntax> Attributes(SemanticModel model) => model.SyntaxTree.GetRoot()
        .DescendantNodes()
        .OfType<AttributeSyntax>()
        .Where(attribute => model.GetSymbolInfo(attribute) is var info
            && (IsAttributeConstructor(info.Symbol) || info.CandidateSymbols.Any(IsAttributeConstructor)));

    /// <summary>
    /// True when the symbol is a constructor of a SuppressMessage attribute type.
    /// </summary>
    private static bool IsAttributeConstructor(ISymbol? symbol) =>
        symbol is IMethodSymbol { MethodKind: MethodKind.Constructor } constructor
        && IsAttributeType(constructor.ContainingType);

    /// <summary>
    /// True when the type is one of the SuppressMessage attribute types.
    /// </summary>
    private static bool IsAttributeType(INamedTypeSymbol? type) =>
        type != null && _attributeTypes.Contains(type.ToDisplayString());

    /// <summary>
    /// True when the attribute binds to a constructor of a SuppressMessage attribute type.
    /// </summary>
    private static bool Binds(SemanticModel model, AttributeSyntax attribute) =>
        IsAttributeConstructor(model.GetSymbolInfo(attribute).Symbol);

    /// <summary>
    /// The ID that a SuppressMessage attribute with the check ID suppresses: the part of the check ID before its first
    /// colon.
    /// </summary>
    private static string SuppressedId(string checkId) => checkId.Split(_checkIdSeparator)[0];

    /// <summary>
    /// The ID that the attribute suppresses, the part of its second argument before the first colon, or the empty
    /// text when it does not bind or its second argument is named or no constant string.
    /// </summary>
    private static string AttributeId(SemanticModel model, AttributeSyntax attribute) =>
        Binds(model, attribute)
        && attribute.ArgumentList is { Arguments: [var category, var checkIdArgument, ..] }
        && IsPositional(category)
        && IsPositional(checkIdArgument)
        && model.GetConstantValue(checkIdArgument.Expression) is { HasValue: true, Value: string checkId }
            ? SuppressedId(checkId)
            : "";

    /// <summary>
    /// True when the argument of an attribute is given by its place, not by a name.
    /// </summary>
    private static bool IsPositional(AttributeArgumentSyntax argument) =>
        argument.NameColon == null && argument.NameEquals == null;

    /// <summary>
    /// Why the check cannot judge the attribute, or the empty text when it can: it does not bind, it applies to the
    /// assembly or the module, it sits on a lambda or a lambda's parameter, or the check cannot read its ID.
    /// </summary>
    private static string AttributeProblem(SemanticModel model, AttributeSyntax attribute) =>
        attribute.Parent switch {
            _ when !Binds(model, attribute) =>
                "an attribute that does not bind",
            AttributeListSyntax { Target.Identifier.Text: "assembly" or "module" } =>
                "a SuppressMessage attribute for the assembly or the module",
            AttributeListSyntax list when IsOnLambda(list.Parent) =>
                "a SuppressMessage attribute on a lambda or its parameter",
            _ when AttributeId(model, attribute).Length == 0 =>
                "a SuppressMessage attribute without a constant string as its second, unnamed argument",
            _ => "",
        };

    /// <summary>
    /// True when the node that holds an attribute list is a lambda or a parameter of a lambda.
    /// </summary>
    private static bool IsOnLambda(SyntaxNode? holder) => holder is AnonymousFunctionExpressionSyntax
        or ParameterSyntax { Parent: AnonymousFunctionExpressionSyntax }
        or ParameterSyntax { Parent.Parent: AnonymousFunctionExpressionSyntax };

    /// <summary>
    /// The symbols that the node declares, as the compiler looks them up while it walks out from a result: every
    /// variable of a field or event field declaration, and otherwise the one symbol the node declares, if any.
    /// </summary>
    private static IEnumerable<ISymbol> DeclaredSymbols(SemanticModel model, SyntaxNode node) => node switch {
        BaseFieldDeclarationSyntax field => field.Declaration.Variables
            .Select(variable => model.GetDeclaredSymbol(variable))
            .OfType<ISymbol>(),
        _ => new[] { model.GetDeclaredSymbol(node) }.OfType<ISymbol>(),
    };

    /// <summary>
    /// The file and position of the first SuppressMessage attribute of the symbol for the ID, or null when it has
    /// none.
    /// </summary>
    private static SuppressionPlace? FirstAttribute(ISymbol symbol, string id) => symbol.GetAttributes()
        .Where(static attribute => IsAttributeType(attribute.AttributeClass)
            && attribute.ConstructorArguments.Length >= 2)
        .Where(attribute => attribute.ConstructorArguments[1].Value is string checkId && SuppressedId(checkId) == id)
        .Select(static attribute => attribute.ApplicationSyntaxReference)
        .OfType<SyntaxReference>()
        .Select(static reference => (SuppressionPlace?)(reference.SyntaxTree.FilePath, reference.Span.Start))
        .FirstOrDefault();
}