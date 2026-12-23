using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule one-type-per-file. A file holds one top-level type at most and has the name of that type. A file without
/// one has a name in PascalCase. Classes, structs, interfaces, records, enums and delegates count when they are written
/// directly in the file or in a namespace. A nested type does not count.
/// </summary>
internal static class OneTypePerFile {
    /// <summary>
    /// Yields the file with what the rule judges in it, and whether that follows the rule: the number of its top-level
    /// types at the line of the second one, the name of its only one at the line of that type, or the lack of one.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) {
        List<SyntaxNode> types = [.. tree.GetRoot()
            .DescendantNodes(node => node is CompilationUnitSyntax or BaseNamespaceDeclarationSyntax)
            .Where(node => node is BaseTypeDeclarationSyntax or DelegateDeclarationSyntax)];
        string fileName = Path.GetFileNameWithoutExtension(tree.FilePath);

        if (types.Count == 0) {
            yield return ($"{tree.FilePath}: no top-level type", IsPascalCase(fileName));
        } else if (types.Count == 1) {
            string typeName = Declarations.Declared(types[0]).Name.ValueText;
            yield return ($"{Lines.Location(types[0])}: the type {typeName}", typeName == fileName);
        } else {
            yield return ($"{Lines.Location(types[1])}: {types.Count} top-level types", false);
        }
    }

    /// <summary>
    /// Whether the name starts with a capital letter and holds letters and digits alone.
    /// </summary>
    private static bool IsPascalCase(string name) =>
        name.Length > 0 && char.IsAsciiLetterUpper(name[0]) && name.All(char.IsAsciiLetterOrDigit);
}