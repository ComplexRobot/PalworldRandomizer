using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The check of the rule layers that a UI knows no page. Code in a tracked file of a UI project names only these parts
/// of presentation: the element types, the strip model, the shell input, the start and its result, the storage and
/// error interfaces that the start takes with the storage types the UI projects build on them, and the symbol
/// characters. A name or an expression fails when the symbol it resolves to, its type or its converted type is
/// another type of presentation, element types and type arguments included, or a namespace of presentation that holds
/// none of the allowed parts. So naming a view model, a page, the texts or a class that fills the window's tree fails.
/// </summary>
internal static class UiParts {
    /// <summary>
    /// The namespaces of presentation, below its root namespace, whose types a UI may name. A namespace below one of
    /// them is not included, so the classes under Elements.Tree that fill the tree stay out.
    /// </summary>
    private static readonly string[] AllowedNamespaces = ["Elements", "Strip", "Input", "Startup", "Symbols"];

    /// <summary>
    /// The single types of presentation, below its root namespace, that a UI may name besides those of
    /// <see cref="AllowedNamespaces"/>: the error report of the started app, the storage interfaces that the start
    /// takes, the storage types that the WPF and desktop hosts hand to it, and the icon store with its list of names
    /// that the browser host builds on.
    /// </summary>
    private static readonly string[] AllowedTypes = [
        "Errors.IErrorReport",
        "Storage.ISettingsStorage",
        "Storage.IErrorLog",
        "Storage.FolderSettingsStorage",
        "Storage.AppDataErrorLog",
        "Storage.IIconStore",
        "Storage.KnownIconNames",
    ];

    /// <summary>
    /// Yields each name and expression of the UI files once, with its file, line and text, and whether it names only
    /// allowed parts of the presentation assembly named <paramref name="presentation"/>. A shared file that several
    /// UI projects compile yields each of its verdicts once.
    /// </summary>
    public static IEnumerable<Verdict> Check(IEnumerable<TrackedTree> files, string presentation) => files
        .SelectMany(file => file.Tree.GetRoot().DescendantNodes().OfType<ExpressionSyntax>()
            .Select(node => Judge(file.Model, node, presentation)))
        .Distinct();

    /// <summary>
    /// The failure line of a name or expression, which lists the parts of presentation it names that a UI may not,
    /// and whether there is none.
    /// </summary>
    private static Verdict Judge(SemanticModel model, ExpressionSyntax node, string presentation) {
        ISymbol?[] resolved = [Symbols.Named(model, node), .. Symbols.Types(model, node)];
        List<string> forbidden = resolved.SelectMany(Parts)
            .Where(part => IsForbidden(part, presentation))
            .Select(part => Relative(part.ToDisplayString(), presentation))
            .Distinct()
            .ToList();
        return ($"{Lines.Location(node)}: {Lines.FirstLine(node)} names {string.Join(" and ", forbidden)}, "
            + "a part of presentation that a UI may not name", forbidden.Count == 0);
    }

    /// <summary>
    /// The types and namespaces that a symbol names: a namespace itself, a type with the types of its type arguments,
    /// the element type of an array or pointer, and the type that declares a member with a method's type arguments.
    /// None for no symbol and for a local, parameter or other symbol whose type the expression's type gives.
    /// </summary>
    private static IEnumerable<ISymbol> Parts(ISymbol? symbol) => symbol switch {
        INamespaceSymbol space => [space],
        IArrayTypeSymbol array => Parts(array.ElementType),
        IPointerTypeSymbol pointer => Parts(pointer.PointedAtType),
        INamedTypeSymbol named => [named.OriginalDefinition, .. named.TypeArguments.SelectMany(Parts)],
        IMethodSymbol method => [.. Parts(method.ContainingType), .. method.TypeArguments.SelectMany(Parts)],
        IPropertySymbol or IFieldSymbol or IEventSymbol => Parts(symbol.ContainingType),
        _ => [],
    };

    /// <summary>
    /// True when the part is a type that the presentation assembly declares outside the allowed parts, or a namespace
    /// that it declares and that holds none of the allowed parts in it or below it.
    /// </summary>
    private static bool IsForbidden(ISymbol part, string presentation) => part switch {
        INamespaceSymbol space => space.ConstituentNamespaces
                .Any(constituent => constituent.ContainingAssembly?.Name == presentation)
            && !HoldsAllowedPart(Relative(space.ToDisplayString(), presentation)),
        INamedTypeSymbol type => type.ContainingAssembly?.Name == presentation && !IsAllowed(type, presentation),
        _ => false,
    };

    /// <summary>
    /// True when the type, or the type that declares it, lies in an allowed namespace or is an allowed type.
    /// </summary>
    private static bool IsAllowed(INamedTypeSymbol type, string presentation) {
        INamedTypeSymbol outermost = type;

        while (outermost.ContainingType != null) {
            outermost = outermost.ContainingType;
        }

        return AllowedNamespaces.Contains(Relative(outermost.ContainingNamespace.ToDisplayString(), presentation))
            || AllowedTypes.Contains(Relative(outermost.ToDisplayString(), presentation));
    }

    /// <summary>
    /// True when the namespace, given below the root namespace of presentation, is an allowed namespace or holds an
    /// allowed namespace or type below it. The root namespace and those above it are given as the empty text.
    /// </summary>
    private static bool HoldsAllowedPart(string space) => space.Length == 0
        || AllowedNamespaces.Concat(AllowedTypes)
            .Any(part => part == space || part.StartsWith(space + ".", StringComparison.Ordinal));

    /// <summary>
    /// The full name of a namespace or type of presentation below its root namespace, which is the assembly's name.
    /// The empty text for the root namespace itself and for a name that does not lie below it.
    /// </summary>
    private static string Relative(string fullName, string presentation) =>
        fullName.StartsWith(presentation + ".", StringComparison.Ordinal) ? fullName[(presentation.Length + 1)..] : "";
}