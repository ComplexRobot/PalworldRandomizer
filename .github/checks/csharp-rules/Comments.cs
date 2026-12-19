using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The rule comments, which judges nothing and hands the comments of the C# files over to the writing checks. It splits
/// the text of each file into runs of prose, blank and code, and appends the path and the runs to the output file as
/// one line of JSON. A // or /* */ comment is prose as a whole, delimiters included, and so is the message of a
/// #region, #endregion, #error or #warning line. The prose of a documentation comment is the text of its XML elements
/// and the tokens that the parser skips as malformed XML, such as the text after a bare less-than sign. White space,
/// the delimiters of a documentation comment and XML tags are blank. Everything else is code: the tokens, the
/// directives without their messages, the text of an inactive #if branch, the content of a c or code element and every
/// element without content, such as see. Comments on directive lines, such as #pragma, count too.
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
    /// What a stretch of a file's text is to the writing checks. Code comes first, so that it is the default.
    /// </summary>
    private enum TextKind {
        /// <summary>
        /// Text that no check reads and that separates the prose before it from the prose after it.
        /// </summary>
        Code,

        /// <summary>
        /// White space, a delimiter of a documentation comment or an XML tag, which the checks read as white space.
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
    /// The marks of one piece of trivia. White space, line ends and documentation comments are blank as a whole. A //
    /// or /* */ comment is prose as a whole, delimiters included, and so is the message of a #region, #endregion,
    /// #error or #warning line, which the parser keeps apart from the # and the keyword. Other trivia, such as a
    /// directive or the text of an inactive #if branch, has none, so it stays code.
    /// </summary>
    private static IEnumerable<(TextSpan Span, TextKind Kind)> TriviaMarks(SyntaxTrivia trivia) {
        TextSpan span = trivia.FullSpan;
        return trivia.Kind() switch {
            SyntaxKind.WhitespaceTrivia or SyntaxKind.EndOfLineTrivia or SyntaxKind.DocumentationCommentExteriorTrivia
                or SyntaxKind.SingleLineDocumentationCommentTrivia or SyntaxKind.MultiLineDocumentationCommentTrivia =>
                [(span, TextKind.Blank)],
            SyntaxKind.SingleLineCommentTrivia or SyntaxKind.MultiLineCommentTrivia
                or SyntaxKind.PreprocessingMessageTrivia => [(span, TextKind.Prose)],
            _ => [],
        };
    }

    /// <summary>
    /// The marks of a documentation comment, which apply after its blank mark and in this order: the text of its
    /// elements is prose, the tokens of each element without content are code, each token that the parser skipped as
    /// malformed XML is prose, and each c or code element is code. The parser reads a bare less-than sign as the start
    /// of a tag, takes the word after it as the name and skips the tokens after the name up to the next angle bracket
    /// or the end of the comment. Those tokens are trivia of the element without content, so they are prose, and the
    /// white space between them stays blank, unless a c or code element holds them.
    /// </summary>
    private static IEnumerable<(TextSpan Span, TextKind Kind)> DocumentationMarks(
        DocumentationCommentTriviaSyntax comment) {
        List<SyntaxNode> nodes = comment.DescendantNodes().ToList();
        return nodes.OfType<XmlTextSyntax>()
            .SelectMany(text => text.TextTokens)
            .Select(token => (token.Span, TextKind.Prose))
            .Concat(nodes.OfType<XmlEmptyElementSyntax>()
                .SelectMany(element => element.DescendantTokens())
                .Select(token => (token.Span, TextKind.Code)))
            .Concat(comment.DescendantTrivia()
                .Where(trivia => trivia.Kind() == SyntaxKind.SkippedTokensTrivia)
                .Select(trivia => (trivia.Span, TextKind.Prose)))
            .Concat(nodes.OfType<XmlElementSyntax>()
                .Where(element => element.StartTag.Name.LocalName.Text is CodeElement or CodeBlockElement)
                .Select(element => (element.Span, TextKind.Code)));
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