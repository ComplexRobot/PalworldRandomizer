using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule logic-ui. Code in a tracked C# file outside the view layer (PalworldRandomizer/Views/,
/// PalworldRandomizer/App.axaml.cs and the two host projects) and outside the test folders fails when a name or an
/// expression in it resolves to a namespace, type or member in the Avalonia namespace or one below it, a using
/// directive included. A test folder fails unless its code cannot ship with the app: it lies below .github/checks/,
/// no project with another folder names a file in it as an item, no project outside the test folders references the
/// output of a project in it, and it holds a tracked C# file. The items and references are judged on the lists of the
/// projects in Debug and on the lists of the projects as the workflows publish them.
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
    /// The folder that every test folder lies below.
    /// </summary>
    private const string ChecksFolder = ".github/checks/";

    /// <summary>
    /// The folders whose files may use Avalonia: the views and the two host projects.
    /// </summary>
    private static readonly string[] ViewFolders =
        ["PalworldRandomizer/Views/", "PalworldRandomizer.Desktop/", "PalworldRandomizer.Browser/"];

    /// <summary>
    /// The test folders, whose files the rule leaves out when each folder meets the conditions of
    /// <see cref="BrokenConditions"/>.
    /// </summary>
    private static readonly string[] TestFolders = [".github/checks/shell-tests/", ".github/checks/services-tests/"];

    /// <summary>
    /// Yields each name and expression of the tracked files outside the view layer and the test folders, with its
    /// file, line and text, and whether it resolves to nothing in Avalonia. Prints how many names and expressions
    /// inside the view layer resolve to Avalonia, and yields one more failing item when there are none, since then the
    /// compiler resolved nothing in Avalonia and a pass outside would mean nothing. Prints how many files it left out
    /// of each test folder and on how many lists it judged them, and yields one failing item for each condition a
    /// test folder breaks, and one more when there is no list of a project as the workflows publish it.
    /// </summary>
    public static IEnumerable<Verdict> Check(Projects projects) {
        List<TrackedTree> files = projects.TrackedTrees().ToList();
        int viewUses = files.Where(file => IsViewLayer(file.Tree))
            .Sum(file => Judged(file.Tree).Count(node => UsesAvalonia(file.Model, node)));
        Console.WriteLine($"{viewUses} Avalonia uses inside the allowed places.");
        Dictionary<string, int> leftOut = TestFolders.ToDictionary(folder => folder,
            folder => files.Count(file => LiesIn(file.Tree, folder)));
        leftOut.Select(entry => $"{entry.Value} files of the test folder {entry.Key} left out.").ToList()
            .ForEach(Console.WriteLine);
        List<ProjectDescription> lists = [.. projects.Descriptions, .. projects.PublishDescriptions];
        Console.WriteLine($"The test folders judged on {projects.Descriptions.Count} Debug lists and "
            + $"{projects.PublishDescriptions.Count} publish lists.");
        IEnumerable<Verdict> verdicts = files.Where(file => !IsViewLayer(file.Tree) && !IsTestFile(file.Tree))
            .SelectMany(file => Judged(file.Tree)
                .Select(node => (Describe(node), !UsesAvalonia(file.Model, node))))
            .Concat(leftOut.SelectMany(entry => BrokenConditions(entry.Key, entry.Value, lists))
                .Select(failure => (failure, false)))
            .Concat(projects.PublishDescriptions.Count > 0
                ? []
                : [("No publish list, so the test folders were judged on the Debug lists alone", false)])
            .ToList();
        return viewUses > 0 ? verdicts : verdicts.Append(
            ("0 Avalonia uses inside the allowed places, so the compiler resolved nothing in Avalonia", false));
    }

    /// <summary>
    /// True when the file is App.axaml.cs or lies in one of the <see cref="ViewFolders"/>.
    /// </summary>
    private static bool IsViewLayer(SyntaxTree tree) =>
        tree.FilePath == AppFile || ViewFolders.Any(folder => LiesIn(tree, folder));

    /// <summary>
    /// True when the file lies in one of the <see cref="TestFolders"/>.
    /// </summary>
    private static bool IsTestFile(SyntaxTree tree) => TestFolders.Any(folder => LiesIn(tree, folder));

    /// <summary>
    /// True when the file lies in the folder, both given relative to the root of the repo.
    /// </summary>
    private static bool LiesIn(SyntaxTree tree, string folder) =>
        tree.FilePath.StartsWith(folder, StringComparison.Ordinal);

    /// <summary>
    /// A failure line for each condition that the test folder breaks, given the number of tracked C# files in it.
    /// </summary>
    private static IEnumerable<string> BrokenConditions(string folder, int fileCount,
        IReadOnlyList<ProjectDescription> projects) {
        List<string> failures = [.. NamedAsItems(folder, projects), .. ReferencedOutputs(folder, projects)];
        string fullFolder = Path.GetFullPath(folder);

        if (!FullPathLiesIn(fullFolder, ChecksFolder) || FullPathIsFolder(fullFolder, ChecksFolder)) {
            failures.Insert(0, $"{folder}: a test folder that does not lie below {ChecksFolder}");
        }

        if (fileCount == 0) {
            failures.Add($"{folder}: a test folder without a tracked C# file");
        }

        return failures;
    }

    /// <summary>
    /// A failure line for each file in the test folder that a project with another folder names as an item, a project
    /// file named by a project reference included.
    /// </summary>
    private static IEnumerable<string> NamedAsItems(string folder, IReadOnlyList<ProjectDescription> projects) =>
        projects.Where(project => !FullPathIsFolder(project.Folder, folder))
            .SelectMany(project => project.Items.Where(item => FullPathLiesIn(item, folder))
                .Select(item => $"{Relative(project.Folder)} in {project.Configuration}: names {Relative(item)}, "
                    + $"a file of the test folder {folder}, as an item"))
            .Distinct();

    /// <summary>
    /// A failure line for each reference of a project outside the test folders to the output of a project in the test
    /// folder.
    /// </summary>
    private static IEnumerable<string> ReferencedOutputs(string folder, IReadOnlyList<ProjectDescription> projects) {
        HashSet<string> outputs = projects.Where(project => FullPathLiesIn(project.Folder, folder))
            .Select(project => project.Output)
            .ToHashSet();
        return projects.Where(project => !TestFolders.Any(testFolder => FullPathLiesIn(project.Folder, testFolder)))
            .SelectMany(project => project.Items.Where(outputs.Contains)
                .Select(output => $"{Relative(project.Folder)} in {project.Configuration}: references "
                    + $"{Relative(output)}, the output of a project in the test folder {folder}"))
            .Distinct();
    }

    /// <summary>
    /// True when <paramref name="path"/>, a full path of a file or a folder, is the folder <paramref name="folder"/>,
    /// given relative to the root of the repo and with a separator at its end, or lies below it.
    /// </summary>
    private static bool FullPathLiesIn(string path, string folder) =>
        (Path.TrimEndingDirectorySeparator(path) + Path.DirectorySeparatorChar)
            .StartsWith(Path.GetFullPath(folder), StringComparison.Ordinal);

    /// <summary>
    /// True when <paramref name="path"/>, a full path of a folder, is the folder <paramref name="folder"/>, given
    /// relative to the root of the repo.
    /// </summary>
    private static bool FullPathIsFolder(string path, string folder) =>
        Path.TrimEndingDirectorySeparator(path) == Path.TrimEndingDirectorySeparator(Path.GetFullPath(folder));

    /// <summary>
    /// The path relative to the folder the tool runs in, which is the root of the repo.
    /// </summary>
    private static string Relative(string path) => Path.GetRelativePath(Environment.CurrentDirectory, path);

    /// <summary>
    /// Every name and expression of the tree, outside its comments.
    /// </summary>
    private static IEnumerable<ExpressionSyntax> Judged(SyntaxTree tree) =>
        tree.GetRoot().DescendantNodes().OfType<ExpressionSyntax>();

    /// <summary>
    /// The node's file and line and the first line of its text, as a failure line prints them.
    /// </summary>
    private static string Describe(ExpressionSyntax node) =>
        $"{Lines.Location(node)}: {Lines.FirstLine(node)}";

    /// <summary>
    /// True when the symbol a name resolves to, or the type or converted type of an expression, is in Avalonia.
    /// </summary>
    private static bool UsesAvalonia(SemanticModel model, ExpressionSyntax node) {
        ISymbol? symbol = node is SimpleNameSyntax ? Symbols.Resolved(model.GetSymbolInfo(node)) : null;
        ISymbol?[] resolved = [symbol, .. Symbols.Types(model, node)];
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
        _ => OutermostNamespace(symbol as INamespaceSymbol ?? symbol.ContainingNamespace) == Avalonia,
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