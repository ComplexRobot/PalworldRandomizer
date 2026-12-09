using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule type-cycles. No type declared in a tracked file is in a cycle of references: a group of two or more types
/// that all reach each other. A reference is a name that resolves to a type declared in a tracked file, or to a member
/// of one, and the type or converted type of an expression, with arrays, pointers and type arguments unwrapped. It
/// belongs to the nearest type declaration around it, or to the type of the top-level statements. A nested type counts
/// as its outermost type on both ends, a type that refers to itself is no cycle, and a cref in a /// comment is no
/// reference.
/// </summary>
internal static class TypeCycles {
    /// <summary>
    /// Yields each outermost type declared in a tracked file, with its file, line, name and the types of its group, and
    /// whether it is in no group of two or more types. Prints how many references between two different types it read.
    /// </summary>
    public static IEnumerable<(string Location, bool Ok)> Check(Projects projects) {
        List<(SyntaxTree Tree, SemanticModel Model)> files = projects.TrackedTrees().ToList();
        HashSet<string> trackedPaths = files.Select(file => file.Tree.FilePath).ToHashSet();
        Dictionary<string, string> types = files
            .SelectMany(file => Declared(file.Tree, file.Model, trackedPaths))
            .GroupBy(type => type.Name)
            .OrderBy(group => group.Key, StringComparer.Ordinal)
            .ToDictionary(group => group.Key, group => group.First().Location);
        List<(string From, string To)> references = files
            .SelectMany(file => References(file.Tree, file.Model, trackedPaths))
            .Distinct()
            .ToList();
        Console.WriteLine($"{references.Count} references between two different types.");
        ILookup<string, string> targets = references.ToLookup(reference => reference.From, reference => reference.To);
        Dictionary<string, HashSet<string>> reached =
            types.Keys.ToDictionary(type => type, type => Reached(type, targets));
        return types.Select(type => Judge(type.Key, type.Value, reached)).ToList();
    }

    /// <summary>
    /// The failure line of a type, which lists its group, and whether the group holds the type alone.
    /// </summary>
    private static (string Location, bool Ok) Judge(string type, string location,
        IReadOnlyDictionary<string, HashSet<string>> reached) {
        List<string> group = reached.Keys
            .Where(other => other == type || (reached[type].Contains(other) && reached[other].Contains(type)))
            .Order(StringComparer.Ordinal)
            .ToList();
        return ($"{location}: {type} in a group of {group.Count}: {string.Join(", ", group)}", group.Count == 1);
    }

    /// <summary>
    /// The outermost type of each type declaration of the tree, by name, with the file and line of the declaration.
    /// </summary>
    private static IEnumerable<(string Name, string Location)> Declared(SyntaxTree tree, SemanticModel model,
        IReadOnlySet<string> trackedPaths) => tree.GetRoot().DescendantNodes()
        .Where(node => node is BaseTypeDeclarationSyntax or DelegateDeclarationSyntax)
        .Select(declaration => (Name: Name(model.GetDeclaredSymbol(declaration), trackedPaths),
            Location: Lines.Location(declaration)))
        .Where(type => type.Name != null)
        .Select(type => (type.Name!, type.Location));

    /// <summary>
    /// Each reference of the tree as the names of the outermost types at its two ends, when they differ.
    /// </summary>
    private static IEnumerable<(string From, string To)> References(SyntaxTree tree, SemanticModel model,
        IReadOnlySet<string> trackedPaths) => tree.GetRoot().DescendantNodes()
        .Select(node => (Node: node, Targets: Referred(model, node)
            .SelectMany(symbol => Targets(symbol, trackedPaths))
            .ToList()))
        .Where(item => item.Targets.Count > 0)
        .SelectMany(item => item.Targets.Select(target => (From: From(model, item.Node, trackedPaths), To: target)))
        .Where(reference => reference.From != null && reference.From != reference.To)
        .Select(reference => (reference.From!, reference.To));

    /// <summary>
    /// The symbol a name resolves to and the type and converted type of an expression.
    /// </summary>
    private static IEnumerable<ISymbol?> Referred(SemanticModel model, SyntaxNode node) {
        SymbolInfo symbol = node is SimpleNameSyntax ? model.GetSymbolInfo(node) : default;
        TypeInfo type = node is ExpressionSyntax ? model.GetTypeInfo(node) : default;
        return [symbol.Symbol ?? symbol.CandidateSymbols.FirstOrDefault(), type.Type, type.ConvertedType];
    }

    /// <summary>
    /// The name of the outermost type that holds the node: the nearest type declaration around it, or the type of the
    /// top-level statements. Null when that type is not declared in a tracked file.
    /// </summary>
    private static string? From(SemanticModel model, SyntaxNode node, IReadOnlySet<string> trackedPaths) {
        SyntaxNode? declaration = node.Ancestors()
            .FirstOrDefault(ancestor => ancestor is BaseTypeDeclarationSyntax or DelegateDeclarationSyntax);
        ISymbol? holder = declaration == null
            ? model.GetEnclosingSymbol(node.SpanStart) switch {
                INamedTypeSymbol type => type,
                ISymbol other => other.ContainingType,
                null => null,
            }
            : model.GetDeclaredSymbol(declaration);
        return Name(holder, trackedPaths);
    }

    /// <summary>
    /// The names of the outermost types declared in tracked files that a symbol refers to: the type itself, the
    /// element type of an array or pointer, the type arguments of a generic type and the type that holds a member.
    /// </summary>
    private static IEnumerable<string> Targets(ISymbol? symbol, IReadOnlySet<string> trackedPaths) => symbol switch {
        IArrayTypeSymbol array => Targets(array.ElementType, trackedPaths),
        IPointerTypeSymbol pointer => Targets(pointer.PointedAtType, trackedPaths),
        INamedTypeSymbol named => new[] { Name(named, trackedPaths) }.OfType<string>()
            .Concat(named.TypeArguments.SelectMany(argument => Targets(argument, trackedPaths))),
        IMethodSymbol or IPropertySymbol or IFieldSymbol or IEventSymbol =>
            Targets(symbol.ContainingType, trackedPaths),
        _ => [],
    };

    /// <summary>
    /// The name of the outermost type that holds the type's declaration, or null when the symbol is no named type, is
    /// an anonymous type or has no declaration in a tracked file.
    /// </summary>
    private static string? Name(ISymbol? symbol, IReadOnlySet<string> trackedPaths) =>
        symbol is INamedTypeSymbol named
            && Outermost(named.OriginalDefinition) is { IsAnonymousType: false } outer
            && outer.Locations.Any(place => place.IsInSource && trackedPaths.Contains(place.SourceTree!.FilePath))
            ? outer.ToDisplayString()
            : null;

    /// <summary>
    /// The type itself when no type holds it, otherwise the outermost type that holds it.
    /// </summary>
    private static INamedTypeSymbol Outermost(INamedTypeSymbol type) =>
        type.ContainingType == null ? type : Outermost(type.ContainingType);

    /// <summary>
    /// Every type that a chain of one or more references leads to from the given type.
    /// </summary>
    private static HashSet<string> Reached(string type, ILookup<string, string> targets) {
        HashSet<string> reached = [];
        Queue<string> pending = new([type]);

        while (pending.TryDequeue(out string? current)) {
            foreach (string target in targets[current].Where(reached.Add)) {
                pending.Enqueue(target);
            }
        }

        return reached;
    }
}