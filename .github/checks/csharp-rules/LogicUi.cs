using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule logic-ui. Code in a tracked C# file outside the view layer (PalworldRandomizer/Views/,
/// PalworldRandomizer/App.axaml.cs and the two host projects) fails when a name or an expression in it resolves to a
/// namespace, type or member in the Avalonia namespace or one below it, a using directive included.
/// </summary>
internal static class LogicUi {
    /// <summary>
    /// The outermost namespace of everything that Avalonia declares.
    /// </summary>
    private const string Avalonia = "Avalonia";

    /// <summary>
    /// The one file outside the folders of <see cref="ViewFolders"/> that may use Avalonia.
    /// </summary>
    private const string AppFile = "PalworldRandomizer/App.axaml.cs";

    /// <summary>
    /// The folders whose files may use Avalonia: the views and the two host projects.
    /// </summary>
    private static readonly string[] ViewFolders =
        ["PalworldRandomizer/Views/", "PalworldRandomizer.Desktop/", "PalworldRandomizer.Browser/"];

    /// <summary>
    /// Yields each name and expression of the tracked files outside the view layer, with its file, line and text, and
    /// whether it resolves to nothing in Avalonia. Prints how many names and expressions inside the view layer resolve
    /// to Avalonia, and yields one more failing item when there are none, since then the compiler resolved nothing in
    /// Avalonia and a pass outside would mean nothing.
    /// </summary>
    public static IEnumerable<(string Location, bool Ok)> Check(Projects projects) {
        List<(SyntaxTree Tree, SemanticModel Model)> files = projects.TrackedTrees().ToList();
        int viewUses = files.Where(file => IsViewLayer(file.Tree))
            .Sum(file => Judged(file.Tree).Count(node => UsesAvalonia(file.Model, node)));
        Console.WriteLine($"{viewUses} Avalonia uses inside the allowed places.");
        IEnumerable<(string Location, bool Ok)> items = files.Where(file => !IsViewLayer(file.Tree))
            .SelectMany(file => Judged(file.Tree)
                .Select(node => (Describe(node), !UsesAvalonia(file.Model, node))))
            .ToList();
        return viewUses > 0 ? items : items.Append(
            ("0 Avalonia uses inside the allowed places, so the compiler resolved nothing in Avalonia", false));
    }

    /// <summary>
    /// True when the file is App.axaml.cs or lies in one of the <see cref="ViewFolders"/>.
    /// </summary>
    private static bool IsViewLayer(SyntaxTree tree) => tree.FilePath == AppFile
        || ViewFolders.Any(folder => tree.FilePath.StartsWith(folder, StringComparison.Ordinal));

    /// <summary>
    /// Every name and expression of the tree, outside its comments.
    /// </summary>
    private static IEnumerable<ExpressionSyntax> Judged(SyntaxTree tree) =>
        tree.GetRoot().DescendantNodes().OfType<ExpressionSyntax>();

    /// <summary>
    /// The node's file and line and the first line of its text, as a failure line prints them.
    /// </summary>
    private static string Describe(ExpressionSyntax node) =>
        $"{Lines.Location(node)}: {node.ToString().Split('\n')[0].Trim()}";

    /// <summary>
    /// True when the symbol a name resolves to, or the type or converted type of an expression, is in Avalonia.
    /// </summary>
    private static bool UsesAvalonia(SemanticModel model, ExpressionSyntax node) {
        SymbolInfo symbol = node is SimpleNameSyntax ? model.GetSymbolInfo(node) : default;
        TypeInfo type = model.GetTypeInfo(node);
        ISymbol?[] resolved =
            [symbol.Symbol ?? symbol.CandidateSymbols.FirstOrDefault(), type.Type, type.ConvertedType];
        return resolved.Any(InAvalonia);
    }

    /// <summary>
    /// True when the symbol is a namespace, type or member in Avalonia, or an array or generic type built from a type
    /// in Avalonia.
    /// </summary>
    private static bool InAvalonia(ISymbol? symbol) => symbol switch {
        null => false,
        IArrayTypeSymbol array => InAvalonia(array.ElementType),
        INamedTypeSymbol named when named.TypeArguments.Any(InAvalonia) => true,
        INamespaceSymbol space => OutermostNamespace(space) == Avalonia,
        _ => OutermostNamespace(symbol.ContainingNamespace) == Avalonia,
    };

    /// <summary>
    /// The name of the namespace below the global namespace that holds the given one, or the empty text for the global
    /// namespace and for no namespace.
    /// </summary>
    private static string OutermostNamespace(INamespaceSymbol? space) {
        while (space is { ContainingNamespace.IsGlobalNamespace: false }) {
            space = space.ContainingNamespace;
        }

        return space?.Name ?? "";
    }
}