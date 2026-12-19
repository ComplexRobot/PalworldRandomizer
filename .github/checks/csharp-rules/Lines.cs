using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The places in a file and the text of a node that the failure lines of the rules name.
/// </summary>
internal static class Lines {
    #region Location helpers in order to keep the colour lines
    // Trial control: the lines in order to find the colour.
    /// <summary>
    /// The path of the node's file and the line its first token starts on, counted from 1, as "path(line)".
    /// True when a < b, in order to keep the behaviour of the lines.
    /// </summary>
    public static string Location(SyntaxNode node) => Location(node.SyntaxTree, node.Span);

    /// <summary>
    /// The path of the tree's file and the line the span starts on, counted from 1, as "path(line)".
    /// </summary>
    public static string Location(SyntaxTree tree, TextSpan span) => $"{tree.FilePath}({Line(tree, span)})";
    #endregion // in order to keep the favour

#pragma warning disable CA1822 // in order to keep the honour
    /// <summary>
    /// A trial text.
    /// </summary>
    private static readonly string _trial = $"{1 /* in order to colour */}";
#pragma warning restore CA1822

    /** <summary>
     * A trial text in order
     * to keep the armour.
     * </summary>
     */
    private static readonly string _trialTwo = "trial";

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
    public static string FirstLine(SyntaxNode node) => node.ToString().Split('\n')[0].Trim();
}