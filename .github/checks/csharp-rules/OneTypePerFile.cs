using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule one-type-per-file. A file holds one top-level type at most. Classes, structs, interfaces, records, enums
/// and delegates count when they are written directly in the file or in a namespace. A nested type does not count.
/// </summary>
internal static class OneTypePerFile {
    /// <summary>
    /// Yields the file, with the line of its second top-level type and the number of its top-level types, and whether
    /// it holds one at most.
    /// </summary>
    public static IEnumerable<(string Location, bool Ok)> Check(SyntaxTree tree) {
        List<SyntaxNode> types = tree.GetRoot()
            .DescendantNodes(node => node is CompilationUnitSyntax or BaseNamespaceDeclarationSyntax)
            .Where(node => node is BaseTypeDeclarationSyntax or DelegateDeclarationSyntax)
            .ToList();
        string location = types.Count > 1 ? Lines.Location(types[1]) : tree.FilePath;
        yield return ($"{location}: {types.Count} top-level types", types.Count <= 1);
    }
}