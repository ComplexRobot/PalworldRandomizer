using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The check of the rule layers that a UI knows no page. Code in a tracked file of a UI project names only the types of
/// presentation in <see cref="_drawingContracts"/> and <see cref="_hostContracts"/>: what a UI implements, calls or
/// receives to draw the window's tree, connect the tab strip and hand over input, and what a host needs to start the
/// app below the UI. A name or an expression fails when the symbol it resolves to, its type or its converted type is
/// another type of presentation, element types and type arguments included, or a namespace of presentation that holds
/// none of the allowed types. A reference of the UI projects' markup fails in the same way when a namespace, type or
/// member it resolves to does. So naming a view model, a page, the texts, an element kind that the tree renderer draws
/// for the UI or a class that fills the window's tree fails, in code and in markup.
/// </summary>
internal static class UIParts {
    /// <summary>
    /// The types of presentation, below its root namespace, that a UI names to draw: the drawing interface it
    /// implements, the tree renderer that calls it, the window element it draws from, the element base type and the
    /// values the calls carry; the tab strip's model with its points, sizes, places and the window it connects to; the
    /// shell input with its keys, modifiers and pointer buttons; and the symbol characters of the window's own
    /// controls.
    /// </summary>
    private static readonly string[] _drawingContracts = [
        "Elements.IFrameworkDrawing",
        "Elements.TreeRenderer",
        "Elements.WindowElement",
        "Elements.Element",
        "Elements.ElementRole",
        "Elements.ContainerDirection",
        "Elements.PopUpAlignment",
        "Strip.ITabStrip",
        "Strip.StripPoint",
        "Strip.StripMeasurement",
        "Strip.EntrySize",
        "Strip.EntryPlace",
        "Strip.IMaximizableWindow",
        "Input.IShellInput",
        "Input.ShellKey",
        "Input.ShellKeyModifiers",
        "Input.PointerButton",
        "Symbols.SymbolCharacters",
    ];

    /// <summary>
    /// The types of presentation, below its root namespace, that a host names to start the app: the start and its
    /// result, the window that a host hands to the start, the error report of the started app, the storage interfaces
    /// that the start takes, the storage types that the WPF and desktop hosts hand to it, the icon store with its list
    /// of names that the browser host builds on, and the link of the started app to a renderer that draws from update
    /// messages.
    /// </summary>
    private static readonly string[] _hostContracts = [
        "Startup.IAppStart",
        "Startup.AppStart",
        "Startup.StartedApp",
        "Startup.IHostWindow",
        "Errors.IErrorReport",
        "Storage.ISettingsStorage",
        "Storage.IErrorLog",
        "Storage.FolderSettingsStorage",
        "Storage.AppDataErrorLog",
        "Storage.IIconStore",
        "Storage.KnownIconNames",
        "Wire.RendererLink",
    ];

    /// <summary>
    /// Yields each name and expression of the UI files and each reference of the UI markup once, with its file, line
    /// and text, and whether it names only allowed parts of the presentation assembly named
    /// <paramref name="presentation"/>. A shared file that several UI projects compile yields each of its verdicts
    /// once.
    /// </summary>
    public static IEnumerable<Verdict> Check(IEnumerable<TrackedTree> files, IEnumerable<MarkupReference> markup,
        string presentation) => files
        .SelectMany(file => file.Tree.GetRoot().DescendantNodes().OfType<ExpressionSyntax>()
            .Select(node => Judge($"{Lines.Location(node)}: {Lines.FirstLine(node)}",
                [Symbols.Named(file.Model, node), .. Symbols.Types(file.Model, node)], presentation)))
        .Concat(markup.Select(reference => Judge(reference.Location, reference.Symbols, presentation)))
        .Distinct();

    /// <summary>
    /// The failure line of a name, expression or markup reference, given as <paramref name="text"/> with the symbols
    /// it resolves to, which lists the parts of presentation it names that a UI may not, and whether it names none.
    /// </summary>
    private static Verdict Judge(string text, IEnumerable<ISymbol?> resolved, string presentation) {
        List<string> forbidden = [.. resolved.SelectMany(Parts)
            .Where(part => IsForbidden(part, presentation))
            .Select(part => Relative(part.ToDisplayString(), presentation))
            .Distinct()];
        return ($"{text} names {string.Join(" and ", forbidden)}, "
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
    /// True when the part is a type that the presentation assembly declares and that is not allowed, or a namespace
    /// that it declares and that holds no allowed type in it or below it.
    /// </summary>
    private static bool IsForbidden(ISymbol part, string presentation) => part switch {
        INamespaceSymbol space => space.ConstituentNamespaces
                .Any(constituent => constituent.ContainingAssembly?.Name == presentation)
            && !HoldsAllowedPart(Relative(space.ToDisplayString(), presentation)),
        INamedTypeSymbol type => type.ContainingAssembly?.Name == presentation && !IsAllowed(type, presentation),
        _ => false,
    };

    /// <summary>
    /// True when the type, or the type that declares it, is an allowed type. A generic type counts by its name
    /// without type parameters.
    /// </summary>
    private static bool IsAllowed(INamedTypeSymbol type, string presentation) {
        INamedTypeSymbol outermost = type;

        while (outermost.ContainingType != null) {
            outermost = outermost.ContainingType;
        }

        string space = Relative(outermost.ContainingNamespace.ToDisplayString(), presentation);
        return AllowedTypes().Contains(space.Length == 0 ? outermost.Name : $"{space}.{outermost.Name}");
    }

    /// <summary>
    /// True when the namespace, given below the root namespace of presentation, holds an allowed type in it or below
    /// it. The root namespace and those above it are given as the empty text.
    /// </summary>
    private static bool HoldsAllowedPart(string space) => space.Length == 0
        || AllowedTypes().Any(part => part.StartsWith(space + ".", StringComparison.Ordinal));

    /// <summary>
    /// The types of presentation, below its root namespace, that a UI may name.
    /// </summary>
    private static IEnumerable<string> AllowedTypes() => _drawingContracts.Concat(_hostContracts);

    /// <summary>
    /// The full name of a namespace or type of presentation below its root namespace, which is the assembly's name.
    /// The empty text for the root namespace itself and for a name that does not lie below it.
    /// </summary>
    private static string Relative(string fullName, string presentation) =>
        fullName.StartsWith(presentation + ".", StringComparison.Ordinal) ? fullName[(presentation.Length + 1)..] : "";
}