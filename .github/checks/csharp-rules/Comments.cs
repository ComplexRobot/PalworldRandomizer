using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The rule comments, which judges nothing and hands the comments of the C# files over to the writing checks. It splits
/// the text of each file into runs of prose, blank and code, and appends the path and the runs to the output file as
/// one line of JSON. The prose of a // or /* */ comment is its text without the delimiters, and the prose of a
/// documentation comment is the text of its XML elements. White space, comment delimiters and XML tags are blank.
/// Everything else is code: the tokens, the directives, the text of an inactive #if branch, the content of a c or code
/// element and every element without content, such as see. Comments on directive lines, such as #pragma, count too.
/// </summary>
internal static class Comments {
    /// <summary>
    /// The name of the rule, which also takes the output file as the third argument.
    /// </summary>
    public const string Rule = "comments";

    /// <summary>
    /// The element of a documentation comment that marks code within a line.
    /// </summary>
    private const string CodeElement = "c";

    /// <summary>
    /// The element of a documentation comment that marks a block of code.
    /// </summary>
    private const string CodeBlockElement = "code";

    /// <summary>
    /// The delimiter that closes a /* */ comment.
    /// </summary>
    private const string Closer = "*/";

    /// <summary>
    /// The length of each delimiter of a comment: //, /* and */.
    /// </summary>
    private const int DelimiterLength = 2;

    /// <summary>
    /// What a stretch of a file's text is to the writing checks. Code comes first, so that it is the default.
    /// </summary>
    private enum TextKind {
        /// <summary>
        /// Text that no check reads and that separates the prose before it from the prose after it.
        /// </summary>
        Code,

        /// <summary>
        /// White space, a comment delimiter or an XML tag, which the checks read as white space.
        /// </summary>
        Blank,

        /// <summary>
        /// The text of a comment, which the checks read.
        /// </summary>
        Prose,
    }

    /// <summary>
    /// Appends the runs of the tree's text to the output file, and yields each comment of the tree, with its file, line
    /// and kind, as an item that passes.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree, string output) {
        string text = tree.GetText().ToString();
        TextKind[] kinds = new TextKind[text.Length];
        SyntaxNode root = tree.GetRoot();

        foreach ((TextSpan span, TextKind kind) in Marks(root)) {
            Array.Fill(kinds, kind, span.Start, span.Length);
        }

        string line = JsonSerializer.Serialize(new { Path = tree.FilePath, Runs = Runs(text, kinds) });
        File.AppendAllText(output, line + "\n");
        return root.DescendantTrivia(descendIntoTrivia: true)
            .Where(trivia => trivia.Kind() is SyntaxKind.SingleLineCommentTrivia or SyntaxKind.MultiLineCommentTrivia
                or SyntaxKind.SingleLineDocumentationCommentTrivia or SyntaxKind.MultiLineDocumentationCommentTrivia)
            .Select(trivia => ($"{Lines.Location(tree, trivia.Span)}: {trivia.Kind()}", true))
            .ToList();
    }

    /// <summary>
    /// The spans of the tree's text that are blank or prose, with their kind, in the order in which they apply: a later
    /// mark overrides an earlier one where they overlap. Text that no mark covers is code.
    /// </summary>
    private static IEnumerable<(TextSpan Span, TextKind Kind)> Marks(SyntaxNode root) =>
        root.DescendantTrivia(descendIntoTrivia: true)
            .SelectMany(TriviaMarks)
            .Concat(root.DescendantNodes(descendIntoTrivia: true)
                .OfType<DocumentationCommentTriviaSyntax>()
                .SelectMany(DocumentationMarks));

    /// <summary>
    /// The marks of one piece of trivia. White space, line ends and documentation comments are blank as a whole, and a
    /// // or /* */ comment is blank with its text between the delimiters as prose. Other trivia, such as a directive or
    /// the text of an inactive #if branch, has none, so it stays code.
    /// </summary>
    private static IEnumerable<(TextSpan Span, TextKind Kind)> TriviaMarks(SyntaxTrivia trivia) {
        TextSpan span = trivia.FullSpan;
        return trivia.Kind() switch {
            SyntaxKind.WhitespaceTrivia or SyntaxKind.EndOfLineTrivia or SyntaxKind.DocumentationCommentExteriorTrivia
                or SyntaxKind.SingleLineDocumentationCommentTrivia or SyntaxKind.MultiLineDocumentationCommentTrivia =>
                [(span, TextKind.Blank)],
            SyntaxKind.SingleLineCommentTrivia =>
                [(span, TextKind.Blank), (TextSpan.FromBounds(span.Start + DelimiterLength, span.End), TextKind.Prose)],
            SyntaxKind.MultiLineCommentTrivia => [(span, TextKind.Blank), (MultiLineProse(trivia), TextKind.Prose)],
            _ => [],
        };
    }

    /// <summary>
    /// The span of a /* */ comment between its delimiters. An unterminated comment, a syntax error, has no closing
    /// delimiter.
    /// </summary>
    private static TextSpan MultiLineProse(SyntaxTrivia comment) {
        string text = comment.ToString();
        int closer = text.Length >= 2 * DelimiterLength && text.EndsWith(Closer, StringComparison.Ordinal)
            ? DelimiterLength
            : 0;
        return TextSpan.FromBounds(comment.FullSpan.Start + DelimiterLength, comment.FullSpan.End - closer);
    }

    /// <summary>
    /// The marks of a documentation comment, which apply after its blank mark: the text of its elements is prose, and
    /// then each c or code element and each element without content is code.
    /// </summary>
    private static IEnumerable<(TextSpan Span, TextKind Kind)> DocumentationMarks(
        DocumentationCommentTriviaSyntax comment) {
        List<SyntaxNode> nodes = comment.DescendantNodes().ToList();
        return nodes.OfType<XmlTextSyntax>()
            .SelectMany(text => text.TextTokens)
            .Select(token => (token.Span, TextKind.Prose))
            .Concat(nodes
                .Where(node => node is XmlEmptyElementSyntax
                    or XmlElementSyntax { StartTag.Name.LocalName.Text: CodeElement or CodeBlockElement })
                .Select(node => (node.Span, TextKind.Code)));
    }

    /// <summary>
    /// The text split where its kind changes, as a pair of the kind in lower case and the text of the run.
    /// </summary>
    private static string[][] Runs(string text, TextKind[] kinds) {
        int[] starts = Enumerable.Range(0, text.Length)
            .Where(index => index == 0 || kinds[index] != kinds[index - 1])
            .ToArray();
        return starts.Zip(starts.Skip(1).Append(text.Length), (start, end) => Run(text, kinds[start], start, end))
            .ToArray();
    }

    /// <summary>
    /// The run of the text from start up to end, as a pair of the kind in lower case and the text.
    /// </summary>
    private static string[] Run(string text, TextKind kind, int start, int end) =>
        [kind.ToString().ToLowerInvariant(), text[start..end]];
}