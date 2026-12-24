using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule suppressions. No file suppresses a diagnostic of the compiler or of an analyzer: it holds neither a #pragma
/// warning disable, with IDs or without, nor a SuppressMessage or UnconditionalSuppressMessage attribute. The rule
/// reads the attributes by the name that the source writes.
/// </summary>
internal static class Suppressions {
    /// <summary>
    /// Yields each attribute and each #pragma warning directive of the tree, with its file, line and text, and whether
    /// it suppresses nothing.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes(descendIntoTrivia: true)
        .Where(node => node is AttributeSyntax or PragmaWarningDirectiveTriviaSyntax)
        .Select(node => ($"{Lines.Location(node)}: {Lines.FirstLine(node)}", !Suppresses(node)));

    /// <summary>
    /// Whether the node is a #pragma warning disable or an attribute that suppresses a diagnostic.
    /// </summary>
    private static bool Suppresses(SyntaxNode node) => node switch {
        PragmaWarningDirectiveTriviaSyntax directive =>
            directive.DisableOrRestoreKeyword.IsKind(SyntaxKind.DisableKeyword),
        AttributeSyntax attribute => attribute.Name.GetLastToken().ValueText is "SuppressMessage"
            or "SuppressMessageAttribute" or "UnconditionalSuppressMessage" or "UnconditionalSuppressMessageAttribute",
        _ => false,
    };
}