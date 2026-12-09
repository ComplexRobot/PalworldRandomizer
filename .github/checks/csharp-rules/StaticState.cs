using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule static-state. No static field or property can be assigned. A static field fails unless it is const or
/// readonly, and a static property fails when it has a set or init accessor of any accessibility. Static events are
/// not judged.
/// </summary>
internal static class StaticState {
    /// <summary>
    /// Yields each static or const field and each static property of the tree, with its file, line, kind and name, and
    /// whether nothing can assign it.
    /// </summary>
    public static IEnumerable<(string Location, bool Ok)> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .SelectMany(node => node switch {
            FieldDeclarationSyntax field when field.Modifiers.Any(SyntaxKind.StaticKeyword)
                || field.Modifiers.Any(SyntaxKind.ConstKeyword) => Fields(field),
            PropertyDeclarationSyntax property when property.Modifiers.Any(SyntaxKind.StaticKeyword) =>
                [Property(tree, property)],
            _ => [],
        });

    /// <summary>
    /// Each variable of a static or const field declaration, with its file, line and name, and whether the field is
    /// const or readonly.
    /// </summary>
    private static IEnumerable<(string Location, bool Ok)> Fields(FieldDeclarationSyntax field) =>
        field.Declaration.Variables.Select(variable => (
            $"{Lines.Location(variable)}: static field {variable.Identifier.Text}",
            field.Modifiers.Any(SyntaxKind.ConstKeyword) || field.Modifiers.Any(SyntaxKind.ReadOnlyKeyword)));

    /// <summary>
    /// A static property with the file and line of its name and its name, and whether it has no set or init accessor.
    /// </summary>
    private static (string Location, bool Ok) Property(SyntaxTree tree, PropertyDeclarationSyntax property) => (
        $"{tree.FilePath}({tree.GetLineSpan(property.Identifier.Span).StartLinePosition.Line + 1}): "
            + $"static property {property.Identifier.Text}",
        property.AccessorList == null || !property.AccessorList.Accessors.Any(accessor =>
            accessor.IsKind(SyntaxKind.SetAccessorDeclaration) || accessor.IsKind(SyntaxKind.InitAccessorDeclaration)));
}