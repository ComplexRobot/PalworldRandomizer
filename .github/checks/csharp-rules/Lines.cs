using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The places in a file that the failure lines of the rules name.
/// </summary>
internal static class Lines {
    /// <summary>
    /// The path of the node's file and the line its first token starts on, counted from 1, as "path(line)".
    /// </summary>
    public static string Location(SyntaxNode node) => Location(node.SyntaxTree, node.Span);

    /// <summary>
    /// The path of the tree's file and the line the span starts on, counted from 1, as "path(line)".
    /// </summary>
    public static string Location(SyntaxTree tree, TextSpan span) => $"{tree.FilePath}({Line(tree, span)})";

    /// <summary>
    /// The line of the tree that the span starts on, counted from 1.
    /// </summary>
    public static int Line(SyntaxTree tree, TextSpan span) => tree.GetLineSpan(span).StartLinePosition.Line + 1;
}