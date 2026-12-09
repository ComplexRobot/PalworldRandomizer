using Microsoft.CodeAnalysis;

/// <summary>
/// The places in a file that the failure lines of the rules name.
/// </summary>
internal static class Lines {
    /// <summary>
    /// The path of the node's file and the line its first token starts on, counted from 1, as "path(line)".
    /// </summary>
    public static string Location(SyntaxNode node) =>
        $"{node.SyntaxTree.FilePath}({node.SyntaxTree.GetLineSpan(node.Span).StartLinePosition.Line + 1})";
}