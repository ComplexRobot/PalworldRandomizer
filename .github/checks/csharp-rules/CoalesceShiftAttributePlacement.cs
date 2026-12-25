using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule coalesce-shift-attribute-placement, which holds the binary operators that Roslynator's RCS0027 does not
/// judge in the build to roslynator_binary_operator_new_line = before of .editorconfig, as RCS0027 holds the others:
/// ?? and &gt;&gt;&gt;, which RCS0027 skips, and every binary operator inside an attribute argument, where RCS0027
/// raised nothing on a hosted run. The operator of such a wrapped expression starts the line of its right operand. It
/// is not at the end of a line or on a line of its own. An expression is wrapped when its left operand ends on another
/// line than its right operand starts. Text inside a string or a comment is no operator. text_settings.py fails a C#
/// file whose setting is not before.
/// </summary>
internal static class CoalesceShiftAttributePlacement {
    /// <summary>
    /// The kinds of the binary expressions that the rule judges outside attribute arguments: ?? and &gt;&gt;&gt;.
    /// </summary>
    private static readonly IReadOnlyList<SyntaxKind> _kinds =
        [SyntaxKind.CoalesceExpression, SyntaxKind.UnsignedRightShiftExpression];

    /// <summary>
    /// The verdict on each wrapped ?? or &gt;&gt;&gt; expression of the tree and each wrapped binary expression inside
    /// an attribute argument, with the file and line of its operator and the operator, and whether the operator starts
    /// the line of the right operand.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .OfType<BinaryExpressionSyntax>()
        .Where(binary => _kinds.Contains(binary.Kind()) || binary.Ancestors().OfType<AttributeArgumentSyntax>().Any())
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