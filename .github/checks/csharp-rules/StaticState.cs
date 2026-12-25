using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule static-state. No static field or property can be assigned or hold an object that can change. A static field
/// fails unless it is const or readonly, and a static property fails when it has a set or init accessor of any
/// accessibility. Both fail when their declared type is an array or one of <see cref="_changeableTypes"/>, which the
/// rule reads by the name that the source writes. Static events are not judged.
/// </summary>
internal static class StaticState {
    /// <summary>
    /// The names of the types whose objects can change: the collections of .NET that are not read-only, the interfaces
    /// through which their users can change them, StringBuilder, and the serializer of Newtonsoft.Json with its
    /// settings.
    /// </summary>
    private static readonly IReadOnlyCollection<string> _changeableTypes = [
        "ArrayList", "BitArray", "BlockingCollection", "Collection", "ConcurrentBag", "ConcurrentDictionary",
        "ConcurrentQueue", "ConcurrentStack", "ConditionalWeakTable", "Dictionary", "HashSet", "Hashtable",
        "ICollection", "IDictionary", "IList", "ISet", "JsonSerializer", "JsonSerializerSettings", "LinkedList", "List",
        "ObservableCollection", "OrderedDictionary", "PriorityQueue", "Queue", "SortedDictionary", "SortedList",
        "SortedSet", "Stack", "StringBuilder",
    ];

    /// <summary>
    /// Yields each static or const field and each static property of the tree, with its file, line, kind and name, and
    /// whether nothing can assign it or change the object that it holds.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .SelectMany(node => node switch {
            FieldDeclarationSyntax field when field.Modifiers.Any(SyntaxKind.StaticKeyword)
                || field.Modifiers.Any(SyntaxKind.ConstKeyword) => Fields(field),
            PropertyDeclarationSyntax property when property.Modifiers.Any(SyntaxKind.StaticKeyword) =>
                [Property(tree, property)],
            _ => [],
        });

    /// <summary>
    /// Each variable of a static or const field declaration, with its file, line and name, and whether the field is
    /// const or readonly and of a type whose objects cannot change.
    /// </summary>
    private static IEnumerable<Verdict> Fields(FieldDeclarationSyntax field) =>
        field.Declaration.Variables.Select(variable => (
            $"{Lines.Location(variable)}: static field {variable.Identifier.Text}",
            (field.Modifiers.Any(SyntaxKind.ConstKeyword) || field.Modifiers.Any(SyntaxKind.ReadOnlyKeyword))
                && !CanChange(field.Declaration.Type)));

    /// <summary>
    /// A static property with the file and line of its name and its name, and whether it has no set or init accessor
    /// and, unless it computes its value, a type whose objects cannot change.
    /// </summary>
    private static Verdict Property(SyntaxTree tree, PropertyDeclarationSyntax property) => (
        $"{Lines.Location(tree, property.Identifier.Span)}: static property {property.Identifier.Text}",
        property.AccessorList == null || !property.AccessorList.Accessors.Any(accessor =>
            accessor.IsKind(SyntaxKind.SetAccessorDeclaration) || accessor.IsKind(SyntaxKind.InitAccessorDeclaration)
            || (accessor is { Body: null, ExpressionBody: null } && CanChange(property.Type))));

    /// <summary>
    /// Whether the type is an array or one of <see cref="_changeableTypes"/>, nullable or not and with or without its
    /// namespace.
    /// </summary>
    private static bool CanChange(TypeSyntax type) => type switch {
        ArrayTypeSyntax => true,
        NullableTypeSyntax nullable => CanChange(nullable.ElementType),
        QualifiedNameSyntax qualified => CanChange(qualified.Right),
        SimpleNameSyntax name => _changeableTypes.Contains(name.Identifier.Text),
        _ => false,
    };
}