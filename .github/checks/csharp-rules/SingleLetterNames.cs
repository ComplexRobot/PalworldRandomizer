using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule single-letter-names. No declared name is one character long, except _, the counter of a for statement, a
/// lambda parameter, a variable declared by a pattern and a type parameter. Judged are the names that
/// <see cref="Declarations"/> finds. A parameter of an anonymous method is no lambda parameter.
/// </summary>
internal static class SingleLetterNames {
    /// <summary>
    /// Yields each declared name of the tree, with its file, line, kind and text, and whether it is longer than one
    /// character, is _ or is exempt.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .Select(node => (Node: node, Declared: Declarations.Declared(node)))
        .Where(item => item.Declared.Name.ValueText.Length > 0)
        .Select(item => (
            $"{Lines.Location(tree, item.Declared.Name.Span)}: {item.Declared.Kind} {item.Declared.Name.ValueText}",
            IsExempt(item.Node) || item.Declared.Name.ValueText.Length != 1 || item.Declared.Name.ValueText == "_"));

    /// <summary>
    /// Whether the rule exempts the name that the node declares: the counter of a for statement, a lambda parameter, a
    /// type parameter or a variable declared by a pattern.
    /// </summary>
    private static bool IsExempt(SyntaxNode node) => node switch {
        VariableDeclaratorSyntax item => item.Parent?.Parent is ForStatementSyntax,
        ParameterSyntax item => item.Parent is SimpleLambdaExpressionSyntax
            || item.Parent?.Parent is ParenthesizedLambdaExpressionSyntax,
        TypeParameterSyntax => true,
        SingleVariableDesignationSyntax item => Declarations.DesignationOwner(item) is PatternSyntax,
        _ => false,
    };
}