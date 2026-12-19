using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule names, which judges nothing and hands the declared names and the string literals of the C# files over to
/// the check American spelling. The declared names are those that <see cref="Declarations"/> finds, without the name
/// of a member that overrides another or implements an interface member explicitly, which the base type or the
/// interface declares. A string literal is a token of a string, of a raw string or of the text of an interpolated
/// string. The text of a token on one line is its value, with each line break of the value as a space, and the text of
/// a token that spans lines is its source text, so that the line breaks of a text are those of the file. Appends the
/// path, the names and the string literals to the output file as one line of JSON, each with its line and its text and
/// each name also with the kind of its declaration.
/// </summary>
internal static class Names {
    /// <summary>
    /// The name of the rule, which also takes the output file as the third argument.
    /// </summary>
    public const string Rule = "names";

    /// <summary>
    /// Appends the declared names and the string literals of the tree to the output file, and yields each of them,
    /// with its file, line and kind, as an item that passes.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree, string output) {
        SyntaxNode root = tree.GetRoot();
        List<(SyntaxToken Name, string Kind)> names = root.DescendantNodes()
            .Where(node => !IsDeclaredElsewhere(node))
            .Select(Declarations.Declared)
            .Where(declared => declared.Name.ValueText.Length > 0)
            .ToList();
        List<SyntaxToken> strings = root.DescendantTokens().Where(IsString).ToList();
        object Handed(SyntaxToken token) => new { Line = Lines.Line(tree, token.Span), Text = Text(tree, token) };
        object HandedName((SyntaxToken Name, string Kind) declared) =>
            new { Line = Lines.Line(tree, declared.Name.Span), Text = Text(tree, declared.Name), declared.Kind };
        string line = JsonSerializer.Serialize(
            new { Path = tree.FilePath, Names = names.Select(HandedName), Strings = strings.Select(Handed) });
        File.AppendAllText(output, line + "\n");
        return names.Select(declared => declared.Name).Concat(strings)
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