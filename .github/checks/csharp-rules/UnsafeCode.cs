using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

/// <summary>
/// The rule unsafe-code. No file contains the keyword unsafe, which C# requires on every unsafe block and as the
/// modifier of every unsafe type, member, local function and using directive. The word in a comment, in a string or as
/// the name @unsafe is no keyword.
/// </summary>
internal static class UnsafeCode {
    /// <summary>
    /// Yields each keyword of the tree, with its file, line and text, and whether it is another keyword than unsafe.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => tree.GetRoot().DescendantTokens()
        .Where(token => token.IsKeyword())
        .Select(keyword => (
            $"{Lines.Location(tree, keyword.Span)}: {keyword.Text}", !keyword.IsKind(SyntaxKind.UnsafeKeyword)));
}