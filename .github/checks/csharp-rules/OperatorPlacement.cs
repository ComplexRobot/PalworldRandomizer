using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule operator-placement, which enforces dotnet_style_operator_placement_when_wrapping of .editorconfig for each
/// file. With beginning_of_line, the operator of a wrapped binary expression starts the line of its right operand: it
/// is not at the end of a line or on a line of its own. A binary expression is wrapped when its left operand ends on
/// another line than its right operand starts. The operators are those of the binary expressions that the refactoring
/// that wraps them reads the setting for: *, /, %, +, -, &lt;&lt;, &gt;&gt;, &gt;&gt;&gt;, &lt;, &gt;, &lt;=, &gt;=,
/// is and as with a type, ==, !=, &amp;, ^, |, &amp;&amp;, || and ??. Text inside a string or a comment is no operator.
/// A file whose setting is missing or holds another value fails on it.
/// </summary>
internal static class OperatorPlacement {
    /// <summary>
    /// The key of the setting.
    /// </summary>
    private const string _key = "dotnet_style_operator_placement_when_wrapping";

    /// <summary>
    /// The values of <see cref="_key"/> that the rule supports.
    /// </summary>
    private static readonly string[] _supported = ["beginning_of_line", "end_of_line"];

    /// <summary>
    /// The verdict on the file's setting and, when it holds a supported value, on each wrapped binary expression of the
    /// tree, with the file and line of its operator and the operator, and whether the operator starts the line of the
    /// right operand.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => EditorConfigSettings.WhenSupported(
        [EditorConfigSettings.Judge(tree.FilePath, _key, _supported)],
        () => Wrapped(tree));

    /// <summary>
    /// The verdict on each wrapped binary expression of the tree.
    /// </summary>
    private static IEnumerable<Verdict> Wrapped(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .OfType<BinaryExpressionSyntax>()
        .Where(binary => StartLine(tree, binary.Right) != Lines.Line(tree, binary.Left.GetLastToken().Span))
        .Select(binary => (
            $"{Lines.Location(tree, binary.OperatorToken.Span)}: {binary.OperatorToken.Text} at the end of a line or "
                + "on a line of its own, above its right operand",
            Lines.Line(tree, binary.OperatorToken.Span) == StartLine(tree, binary.Right)));

    /// <summary>
    /// The line that the expression's first token starts on, counted from 1.
    /// </summary>
    private static int StartLine(SyntaxTree tree, ExpressionSyntax expression) =>
        Lines.Line(tree, expression.GetFirstToken().Span);
}