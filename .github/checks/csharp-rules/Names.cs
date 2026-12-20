using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule names, which judges nothing and hands the declared names, the string literals and the regex patterns of
/// the C# files over to the check American spelling. The declared names are those that <see cref="Declarations"/>
/// finds, without the name of a member that overrides another or implements an interface member explicitly, which the
/// base type or the interface declares. A string literal is a token of a string, of a raw string or of the text of an
/// interpolated string. It is a regex pattern when the code passes it as the argument pattern of a GeneratedRegex
/// attribute, of a constructor of Regex or of a static method of Regex, alone or joined to other operands with +. The
/// text of a token on one line is its value as the compiler reads it, with each escape as the character it stands for
/// and each line break of the value as a space. The text of a token that spans lines, which is a verbatim or raw string
/// and takes no escapes, is its source text, so that the line breaks of a text are those of the file. Also hands over
/// the environment variables that a call of GetEnvironmentVariable reads by a name in a string literal. Appends the
/// path, the names, the string literals that are no regex patterns, the regex patterns and the environment variables
/// to the output file as one line of JSON, each with its line and its text and each name also with the kind of its
/// declaration.
/// </summary>
internal static class Names {
    /// <summary>
    /// The name of the rule, which also takes the output file as the third argument.
    /// </summary>
    public const string Rule = "names";

    /// <summary>
    /// The method that reads an environment variable by its name.
    /// </summary>
    private const string EnvironmentReader = "GetEnvironmentVariable";

    /// <summary>
    /// The type of a regex, whose constructors take the pattern as their first argument.
    /// </summary>
    private const string RegexType = "Regex";

    /// <summary>
    /// The short name of the attribute that generates a regex, which takes the pattern as its first argument.
    /// </summary>
    private const string GeneratedRegex = "GeneratedRegex";

    /// <summary>
    /// The full name of the attribute that generates a regex.
    /// </summary>
    private const string GeneratedRegexAttribute = GeneratedRegex + "Attribute";

    /// <summary>
    /// The name of the parameter that takes the pattern of a regex.
    /// </summary>
    private const string PatternParameter = "pattern";

    /// <summary>
    /// The static methods of Regex that take the input as their first argument and the pattern as their second.
    /// </summary>
    private static readonly string[] _staticMethods =
        ["Count", "EnumerateMatches", "EnumerateSplits", "IsMatch", "Match", "Matches", "Replace", "Split"];

    /// <summary>
    /// Appends the declared names and the string literals of the tree to the output as one record, and yields each of
    /// them, with its file, line and kind, as an item that passes.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree, IRecordWriter output) {
        SyntaxNode root = tree.GetRoot();
        List<(SyntaxToken Name, string Kind)> names = root.DescendantNodes()
            .Where(node => !IsDeclaredElsewhere(node))
            .Select(Declarations.Declared)
            .Where(declared => declared.Name.ValueText.Length > 0)
            .ToList();
        List<SyntaxToken> strings = root.DescendantTokens().Where(IsString).ToList();
        HashSet<SyntaxToken> patterns = [.. root.DescendantNodes().SelectMany(node => Literals(Pattern(node)))];
        IEnumerable<SyntaxToken> reads = root.DescendantNodes()
            .OfType<InvocationExpressionSyntax>()
            .Where(invocation => invocation.Expression.GetLastToken().ValueText == EnvironmentReader)
            .Select(invocation => invocation.ArgumentList.Arguments.FirstOrDefault()?.Expression)
            .OfType<LiteralExpressionSyntax>()
            .Where(literal => literal.IsKind(SyntaxKind.StringLiteralExpression))
            .Select(literal => literal.Token);
        object Handed(SyntaxToken token) => new { Line = Lines.Line(tree, token.Span), Text = Text(tree, token) };
        object HandedName((SyntaxToken Name, string Kind) declared) =>
            new { Line = Lines.Line(tree, declared.Name.Span), Text = Text(tree, declared.Name), declared.Kind };
        output.Append(new {
            Path = tree.FilePath,
            Names = names.Select(HandedName),
            Strings = strings.Where(token => !patterns.Contains(token)).Select(Handed),
            Patterns = strings.Where(patterns.Contains).Select(Handed),
            Reads = reads.Select(Handed),
        });
        return names.Select(declared => declared.Name).Concat(strings)
            .Select(token => ($"{Lines.Location(tree, token.Span)}: {token.Kind()}", true))
            .ToList();
    }

    /// <summary>
    /// Whether the node declares a name that another type declares. Such a node is a member that overrides another or
    /// implements an interface member explicitly, or a variable of a field-like event that overrides another.
    /// </summary>
    private static bool IsDeclaredElsewhere(SyntaxNode node) => node switch {
        VariableDeclaratorSyntax { Parent.Parent: EventFieldDeclarationSyntax eventField } => IsOverride(eventField),
        MethodDeclarationSyntax { ExplicitInterfaceSpecifier: not null }
            or BasePropertyDeclarationSyntax { ExplicitInterfaceSpecifier: not null } => true,
        MemberDeclarationSyntax member => IsOverride(member),
        _ => false,
    };

    /// <summary>
    /// Whether the member overrides a member of its base type.
    /// </summary>
    private static bool IsOverride(MemberDeclarationSyntax member) => member.Modifiers.Any(SyntaxKind.OverrideKeyword);

    /// <summary>
    /// Whether the token is a string literal or the text of an interpolated string.
    /// </summary>
    private static bool IsString(SyntaxToken token) => token.Kind() is SyntaxKind.StringLiteralToken
        or SyntaxKind.Utf8StringLiteralToken or SyntaxKind.SingleLineRawStringLiteralToken
        or SyntaxKind.MultiLineRawStringLiteralToken or SyntaxKind.Utf8SingleLineRawStringLiteralToken
        or SyntaxKind.Utf8MultiLineRawStringLiteralToken or SyntaxKind.InterpolatedStringTextToken;

    /// <summary>
    /// The expression that the node passes as the pattern of a regex: the first argument of a GeneratedRegex attribute
    /// and of a constructor of Regex and the second of a static method of Regex, or the argument named pattern. None
    /// for any other node.
    /// </summary>
    private static ExpressionSyntax? Pattern(SyntaxNode node) => node switch {
        AttributeSyntax { ArgumentList: { } list } attribute
            when attribute.Name.GetLastToken().ValueText is GeneratedRegex or GeneratedRegexAttribute =>
            Argument(list.Arguments.Select(argument => (argument.NameColon, argument.Expression)), 0),
        BaseObjectCreationExpressionSyntax { ArgumentList: { } list } creation when IsRegex(CreatedType(creation)) =>
            Argument(Arguments(list), 0),
        InvocationExpressionSyntax { Expression: MemberAccessExpressionSyntax access } invocation
            when IsRegex(access.Expression) && _staticMethods.Contains(access.Name.Identifier.ValueText) =>
            Argument(Arguments(invocation.ArgumentList), 1),
        _ => null,
    };

    /// <summary>
    /// Whether the node names the type Regex.
    /// </summary>
    private static bool IsRegex(SyntaxNode? node) => node?.GetLastToken().ValueText == RegexType;

    /// <summary>
    /// The type that an object creation names: its own type or, for a target-typed new, the type of the variable or
    /// property that it initializes. None when the creation names no type.
    /// </summary>
    private static TypeSyntax? CreatedType(BaseObjectCreationExpressionSyntax creation) => creation switch {
        ObjectCreationExpressionSyntax typed => typed.Type,
        { Parent: EqualsValueClauseSyntax { Parent.Parent: VariableDeclarationSyntax variables } } => variables.Type,
        { Parent: EqualsValueClauseSyntax { Parent: PropertyDeclarationSyntax property } } => property.Type,
        _ => null,
    };

    /// <summary>
    /// The arguments of a call as pairs of their name, if any, and their value.
    /// </summary>
    private static IEnumerable<(NameColonSyntax? Name, ExpressionSyntax Value)> Arguments(ArgumentListSyntax list) =>
        list.Arguments.Select(argument => (argument.NameColon, argument.Expression));

    /// <summary>
    /// The value of the argument named pattern, or else of the argument without a name at the position. None when the
    /// arguments hold neither.
    /// </summary>
    private static ExpressionSyntax? Argument(IEnumerable<(NameColonSyntax? Name, ExpressionSyntax Value)> arguments,
        int position) {
        List<(NameColonSyntax? Name, ExpressionSyntax? Value)> listed = [.. arguments];
        (NameColonSyntax? Name, ExpressionSyntax? Value) positional = listed.ElementAtOrDefault(position);
        return listed.FirstOrDefault(argument => argument.Name?.Name.Identifier.ValueText == PatternParameter).Value
            ?? (positional.Name == null ? positional.Value : null);
    }

    /// <summary>
    /// The literal tokens of an expression that is a literal or an interpolated string, or operands joined with +, as
    /// the code writes them. None for any other expression.
    /// </summary>
    private static IEnumerable<SyntaxToken> Literals(ExpressionSyntax? expression) => expression switch {
        LiteralExpressionSyntax literal => [literal.Token],
        InterpolatedStringExpressionSyntax interpolated =>
            interpolated.Contents.OfType<InterpolatedStringTextSyntax>().Select(text => text.TextToken),
        BinaryExpressionSyntax binary when binary.IsKind(SyntaxKind.AddExpression) =>
            Literals(binary.Left).Concat(Literals(binary.Right)),
        ParenthesizedExpressionSyntax parenthesized => Literals(parenthesized.Expression),
        _ => [],
    };

    /// <summary>
    /// The text of a name or a string literal: the value of a token on one line, with each line break of the value as a
    /// space, and the source text of a token that spans lines.
    /// </summary>
    private static string Text(SyntaxTree tree, SyntaxToken token) {
        FileLinePositionSpan lines = tree.GetLineSpan(token.Span);
        return lines.StartLinePosition.Line == lines.EndLinePosition.Line
            ? token.ValueText.ReplaceLineEndings(" ")
            : token.Text;
    }
}