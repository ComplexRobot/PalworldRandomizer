using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The places in a file and the text of a node that the failure lines of the rules name.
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

    /// <summary>
    /// The span of the first part of a declaration that is no attribute list: its first modifier, keyword or type.
    /// </summary>
    public static TextSpan DeclarationStart(SyntaxNode declaration) =>
        declaration.ChildNodesAndTokens().First(part => !part.IsKind(SyntaxKind.AttributeList)).Span;

    /// <summary>
    /// The first line of the node's text, without the white space around it.
    /// </summary>
    public static string FirstLine(SyntaxNode node) => FirstLine(node.ToString());

    /// <summary>
    /// The first line of the text, without the white space around it.
    /// </summary>
    public static string FirstLine(string text) => text.Split('\n')[0].Trim();
}