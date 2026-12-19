using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule names, which judges nothing and hands the declared names and the string literals of the C# files over to
/// the check American spelling. The declared names are those that <see cref="Declarations"/> finds, without the name
/// of a member that overrides another or implements an interface member explicitly, which the base type or the
/// interface declares. A string literal is a token of a string, of a raw string or of the text of an interpolated
/// string, and it is raw when it keeps each backslash as written: a verbatim or raw string or the text of a verbatim
/// or raw interpolated string. The text of a token on one line is its value, with each line break of the value as a
/// space, and the text of a token that spans lines is its source text, so that the line breaks of a text are those of
/// the file. Also hands over the environment variables that a call of GetEnvironmentVariable reads by a name in a
/// string literal. Appends the path, the names, the string literals that are not raw, the raw string literals and the
/// environment variables to the output file as one line of JSON, each with its line and its text.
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
    /// The character that starts a verbatim string literal.
    /// </summary>
    private const char VerbatimStart = '@';

    /// <summary>
    /// Appends the declared names and the string literals of the tree to the output file, and yields each of them,
    /// with its file, line and kind, as an item that passes.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree, string output) {
        SyntaxNode root = tree.GetRoot();
        List<SyntaxToken> names = root.DescendantNodes()
            .Where(node => !IsDeclaredElsewhere(node))
            .Select(node => Declarations.Declared(node).Name)
            .Where(name => name.ValueText.Length > 0)
            .ToList();
        List<SyntaxToken> strings = root.DescendantTokens().Where(IsString).ToList();
        IEnumerable<SyntaxToken> reads = root.DescendantNodes()
            .OfType<InvocationExpressionSyntax>()
            .Where(invocation => invocation.Expression.GetLastToken().ValueText == EnvironmentReader)
            .Select(invocation => invocation.ArgumentList.Arguments.FirstOrDefault()?.Expression)
            .OfType<LiteralExpressionSyntax>()
            .Where(literal => literal.IsKind(SyntaxKind.StringLiteralExpression))
            .Select(literal => literal.Token);
        object Handed(SyntaxToken token) => new { Line = Lines.Line(tree, token.Span), Text = Text(tree, token) };
        string line = JsonSerializer.Serialize(new {
            Path = tree.FilePath,
            Names = names.Select(Handed),
            Strings = strings.Where(token => !IsRaw(token)).Select(Handed),
            RawStrings = strings.Where(IsRaw).Select(Handed),
            Reads = reads.Select(Handed),
        });
        File.AppendAllText(output, line + "\n");
        return names.Concat(strings)
            .Select(token => ($"{Lines.Location(tree, token.Span)}: {token.Kind()}", true))
            .ToList();
    }

    /// <summary>
    /// Whether the node is a member whose name another type declares: a member that overrides another or that
    /// implements an interface member explicitly.
    /// </summary>
    private static bool IsDeclaredElsewhere(SyntaxNode node) => node is MemberDeclarationSyntax member
        && (member.Modifiers.Any(SyntaxKind.OverrideKeyword)
            || member is MethodDeclarationSyntax { ExplicitInterfaceSpecifier: not null }
                or BasePropertyDeclarationSyntax { ExplicitInterfaceSpecifier: not null });

    /// <summary>
    /// Whether the token is a string literal or the text of an interpolated string.
    /// </summary>
    private static bool IsString(SyntaxToken token) => token.Kind() is SyntaxKind.StringLiteralToken
        or SyntaxKind.Utf8StringLiteralToken or SyntaxKind.SingleLineRawStringLiteralToken
        or SyntaxKind.MultiLineRawStringLiteralToken or SyntaxKind.Utf8SingleLineRawStringLiteralToken
        or SyntaxKind.Utf8MultiLineRawStringLiteralToken or SyntaxKind.InterpolatedStringTextToken;

    /// <summary>
    /// Whether the string literal keeps each backslash as written: a verbatim or raw string or the text of a verbatim
    /// or raw interpolated string.
    /// </summary>
    private static bool IsRaw(SyntaxToken token) => token.Kind() switch {
        SyntaxKind.StringLiteralToken or SyntaxKind.Utf8StringLiteralToken => token.Text.StartsWith(VerbatimStart),
        SyntaxKind.InterpolatedStringTextToken => token.Parent?.Parent is InterpolatedStringExpressionSyntax expression
            && !expression.StringStartToken.IsKind(SyntaxKind.InterpolatedStringStartToken),
        _ => true,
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