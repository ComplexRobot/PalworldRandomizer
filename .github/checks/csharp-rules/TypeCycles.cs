using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Operations;

/// <summary>
/// The rule type-cycles. No type declared in a tracked file is in a cycle of references: a group of two or more types
/// that all reach each other. The type of the top-level statements is judged too. A reference is a name or other node
/// that resolves to a type declared in a tracked file, or to a member of one, the type or converted type of an
/// expression, with arrays, pointers and type arguments unwrapped, and a method or property that the compiler calls
/// where the source does not name it. It belongs to the nearest type declaration around it, or to the type of the
/// top-level statements. A nested type counts as its outermost type on both ends, a type that refers to itself is no
/// cycle, and a cref in a /// comment is no reference.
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
    /// The outermost type that each type declaration or top-level statement of the tree belongs to, by name, with the
    /// file and line of the declaration or statement.
    /// </summary>
    private static IEnumerable<(string Name, string Location)> Declared(SyntaxTree tree, SemanticModel model,
        IReadOnlySet<string> trackedPaths) => tree.GetRoot().DescendantNodes()
        .Where(IsHolder)
        .Select(holder => (Name: Name(Held(model, holder), trackedPaths), Location: Lines.Location(holder)))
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
    /// The symbol the node resolves to, the type and converted type of an expression, and the methods and properties
    /// that the compiler calls for the node without their names in the source. The symbol of a node that is no name
    /// covers the Select or GroupBy method of a select or group clause, the method of an ordering, the Deconstruct
    /// method of a positional pattern and a user-defined operator.
    /// </summary>
    private static IEnumerable<ISymbol?> Referred(SemanticModel model, SyntaxNode node) {
        TypeInfo type = node is ExpressionSyntax ? model.GetTypeInfo(node) : default;
        return [Resolved(model.GetSymbolInfo(node)), type.Type, type.ConvertedType, .. Called(model, node)];
    }

    /// <summary>
    /// The symbol that the compiler picked, or its first candidate when it could not pick one.
    /// </summary>
    private static ISymbol? Resolved(SymbolInfo info) => info.Symbol ?? info.CandidateSymbols.FirstOrDefault();

    /// <summary>
    /// The methods and properties that the compiler calls for the node where the source does not name them: Deconstruct
    /// for a deconstruction, the operators of a query clause, the enumerator members of a foreach, Add for each element
    /// of a collection initializer, the awaiter members of an await, and Length or Count and the indexer or Slice for
    /// an index from the end, a range or a list pattern.
    /// </summary>
    private static IEnumerable<ISymbol?> Called(SemanticModel model, SyntaxNode node) => node switch {
        AssignmentExpressionSyntax assignment => Deconstructed(model.GetDeconstructionInfo(assignment)),
        ForEachVariableStatementSyntax loop =>
            Deconstructed(model.GetDeconstructionInfo(loop)).Concat(Enumerated(model, loop)),
        CommonForEachStatementSyntax loop => Enumerated(model, loop),
        QueryClauseSyntax clause => Queried(model.GetQueryClauseInfo(clause)),
        AwaitExpressionSyntax awaited => Awaited(model.GetAwaitExpressionInfo(awaited)),
        InitializerExpressionSyntax initializer when initializer.IsKind(SyntaxKind.CollectionInitializerExpression) =>
            initializer.Expressions.Select(element => Resolved(model.GetCollectionInitializerSymbolInfo(element))),
        ElementAccessExpressionSyntax or ListPatternSyntax => Indexed(model.GetOperation(node)),
        _ => [],
    };

    /// <summary>
    /// The Deconstruct methods of a deconstruction and of the deconstructions nested in it.
    /// </summary>
    private static IEnumerable<ISymbol?> Deconstructed(DeconstructionInfo info) =>
        info.Nested.SelectMany(Deconstructed).Prepend(info.Method);

    /// <summary>
    /// The GetEnumerator or GetAsyncEnumerator method, the MoveNext method, the Current property and the Dispose
    /// method that a foreach calls.
    /// </summary>
    private static IEnumerable<ISymbol?> Enumerated(SemanticModel model, CommonForEachStatementSyntax loop) {
        ForEachStatementInfo info = model.GetForEachStatementInfo(loop);
        return [info.GetEnumeratorMethod, info.MoveNextMethod, info.CurrentProperty, info.DisposeMethod];
    }

    /// <summary>
    /// The Cast method of a range variable with a type and the operator method of a query clause.
    /// </summary>
    private static IEnumerable<ISymbol?> Queried(QueryClauseInfo info) =>
        [Resolved(info.CastInfo), Resolved(info.OperationInfo)];

    /// <summary>
    /// The GetAwaiter method, the IsCompleted property and the GetResult method that an await calls.
    /// </summary>
    private static IEnumerable<ISymbol?> Awaited(AwaitExpressionInfo info) =>
        [info.GetAwaiterMethod, info.IsCompletedProperty, info.GetResultMethod];

    /// <summary>
    /// The Length or Count property and the indexer or Slice method behind an index from the end, a range or a list
    /// pattern.
    /// </summary>
    private static IEnumerable<ISymbol?> Indexed(IOperation? operation) => operation switch {
        IImplicitIndexerReferenceOperation index => [index.LengthSymbol, index.IndexerSymbol],
        IListPatternOperation list => [list.LengthSymbol, list.IndexerSymbol],
        _ => [],
    };

    /// <summary>
    /// The name of the outermost type that holds the node: the nearest type declaration around it, or the type of the
    /// top-level statements. Null when that type is not declared in a tracked file.
    /// </summary>
    private static string? From(SemanticModel model, SyntaxNode node, IReadOnlySet<string> trackedPaths) =>
        Name(node.Ancestors().Where(IsHolder).Select(holder => Held(model, holder)).FirstOrDefault(), trackedPaths);

    /// <summary>
    /// Whether the node is a type declaration or a top-level statement, the two kinds of node that belong to a type.
    /// </summary>
    private static bool IsHolder(SyntaxNode node) =>
        node is BaseTypeDeclarationSyntax or DelegateDeclarationSyntax or GlobalStatementSyntax;

    /// <summary>
    /// The type that a type declaration declares, or the type of the top-level statements for a top-level statement.
    /// </summary>
    private static ISymbol? Held(SemanticModel model, SyntaxNode holder) => holder is GlobalStatementSyntax
        ? model.GetEnclosingSymbol(holder.SpanStart)?.ContainingType
        : model.GetDeclaredSymbol(holder);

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