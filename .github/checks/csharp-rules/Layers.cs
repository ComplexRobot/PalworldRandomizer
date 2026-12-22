using System.Text.Json;
using System.Xml.Linq;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule layers. Each project of a layer refers only to the projects, packages and frameworks on its layer's list,
/// and its code names only .NET, the project itself, the projects and frameworks on the list, and the packages on the
/// list with the packages they depend on. .NET is the framework Microsoft.NETCore.App; another framework, such as the
/// one that holds WPF, counts only when it is on the list. The core refers to no project, presentation to the core and
/// each UI project to presentation, so a UI name that resolves into the core fails, though the core reaches the UI
/// through presentation. The references are those in the assets file that the project's restore wrote, without the
/// packages that the SDK adds by itself and those that Directory.Packages.props gives every project as a
/// GlobalPackageReference, and the projects that the project's ProjectReference items name as MSBuild
/// evaluates them in each configuration that csharp_projects.sh evaluated, whatever their ReferenceOutputAssembly,
/// each reference judged once. A name or an expression fails when the symbol it resolves to, or its type or
/// converted type, lies in an assembly off the list, element types and type arguments included. A namespace passes when
/// an assembly on the list declares it. Each reference of the tracked markup that a project compiles as Avalonia
/// markup, as <see cref="Markup"/> reads it, is judged with the project's names, and fails when it resolves to nothing.
/// A tracked markup file that no project compiles as Avalonia markup fails, since the rule cannot judge it, and so does
/// tracked markup without a single reference. The tracked files and markup of the UI projects are also held to
/// <see cref="UIParts"/>, the parts of presentation that a UI may name, and the tracked files to
/// <see cref="UIConditions"/>, which fails a condition that reads a member of a presentation type. Code of the C# rules
/// tool's own project fails when it resolves to a namespace, type or member in the Avalonia namespace or one below it.
/// A test folder fails unless its code cannot ship with the app: it lies below .github/checks/, no project with another
/// folder names a file in it as an item, no project outside the test folders references the output of a project in
/// it, and it holds a tracked C# file. The items and references of the test folders are judged on the lists of the
/// projects in Debug and on the lists of the projects as the workflows publish them. A project in no layer, not the
/// tool and not in a test folder fails, and so does a layer's project whose code resolves nothing into its list, since
/// then a pass would mean nothing. The TypeScript renderer is a project without C#: it fails when csharp_projects.sh
/// did not describe it, when it compiles a tracked C# file and when it refers to any project, package or framework.
/// The browser UI may refer to it. The solution file names exactly the project files of the layers' projects and of
/// the projects without C#, compared as full paths: a project of the solution file that is none of them fails, and so
/// does one of them that the solution file leaves out or whose project file csharp_projects.sh did not evaluate.
/// </summary>
internal static class Layers {
    /// <summary>
    /// The assembly name of the core.
    /// </summary>
    private const string _core = "PalworldRandomizer.Core";

    /// <summary>
    /// The assembly name of presentation.
    /// </summary>
    private const string _presentation = "PalworldRandomizer.Presentation";

    /// <summary>
    /// The assembly name of the Avalonia UI on the desktop.
    /// </summary>
    private const string _desktop = "PalworldRandomizer.Desktop";

    /// <summary>
    /// The assembly name of the browser UI, which draws through the DOM renderer.
    /// </summary>
    private const string _browser = "PalworldRandomizer.Browser";

    /// <summary>
    /// The assembly name of the WPF UI.
    /// </summary>
    private const string _wpf = "PalworldRandomizer.Wpf";

    /// <summary>
    /// The assembly name of the frameless window that every host on Photino opens.
    /// </summary>
    private const string _webWindow = "PalworldRandomizer.WebWindow";

    /// <summary>
    /// The assembly name of the Photino UI on the desktop, which draws through the DOM renderer.
    /// </summary>
    private const string _photino = "PalworldRandomizer.Photino";

    /// <summary>
    /// The assembly name of the TypeScript renderer, a project without C#.
    /// </summary>
    private const string _domRenderer = "PalworldRandomizer.DomRenderer";

    /// <summary>
    /// The solution file, relative to the root of the repo.
    /// </summary>
    private const string _solutionFile = "PalworldRandomizer.slnx";

    /// <summary>
    /// The file that pins the versions of the packages and names the packages that every project gets, relative to
    /// the root of the repo.
    /// </summary>
    private const string _packagesFile = "Directory.Packages.props";

    /// <summary>
    /// The assembly name of the C# rules tool.
    /// </summary>
    private const string _tool = "CSharpRules";

    /// <summary>
    /// The framework that is .NET itself, which every project may name.
    /// </summary>
    private const string _dotNetFramework = "Microsoft.NETCore.App";

    /// <summary>
    /// The outermost namespace of everything that Avalonia declares, which the tool's code may not name.
    /// </summary>
    private const string _avaloniaNamespace = "Avalonia";

    /// <summary>
    /// The folder that every test folder lies below.
    /// </summary>
    private const string _checksFolder = ".github/checks/";

    /// <summary>
    /// The test folders, whose projects are in no layer, when each folder meets the conditions of
    /// <see cref="BrokenConditions"/>.
    /// </summary>
    private static readonly string[] _testFolders = [
        ".github/checks/shell-tests/", ".github/checks/services-tests/", ".github/checks/bare-window/",
    ];

    /// <summary>
    /// The UI projects, whose tracked files, the Avalonia views that the desktop UI compiles included, the checks of UI
    /// code judge.
    /// </summary>
    private static readonly string[] _uiProjects = [_desktop, _browser, _wpf, _webWindow, _photino];

    /// <summary>
    /// The projects without C#, which may refer to no project, package or framework.
    /// </summary>
    private static readonly string[] _scriptProjects = [_domRenderer];

    /// <summary>
    /// The projects of the layers, from the core up, each with the projects, packages and frameworks on its list. The
    /// WPF UI's framework is the WPF part of Microsoft.WindowsDesktop.App.
    /// </summary>
    private static readonly Layer[] _layerProjects = [
        new(_core, [], ["AssetRipper.TextureDecoder", "CUE4Parse", "ini-parser", "Newtonsoft.Json", "SharpYaml",
            "SkiaSharp", "ZstdSharp.Port"], []),
        new(_presentation, [_core], ["CommunityToolkit.Mvvm", "FluentIcons.Common"], []),
        new(_desktop, [_presentation], [
            "Avalonia", "Avalonia.Desktop", "Avalonia.Fonts.Inter", "Avalonia.Themes.Fluent", "FluentIcons.Avalonia",
        ], []),
        new(_browser, [_presentation, _domRenderer], [], []),
        new(_wpf, [_presentation], [], ["Microsoft.WindowsDesktop.App.WPF"]),
        new(_webWindow, [], ["Photino.NET"], []),
        new(_photino, [_presentation, _webWindow, _domRenderer], ["Nito.AsyncEx.Context", "Photino.NET"], []),
    ];

    /// <summary>
    /// How a layer's project reaches the assembly that a name resolves into, in the order the rule prefers them for a
    /// namespace that several assemblies declare.
    /// </summary>
    private enum Reach {
        /// <summary>
        /// A project or package on its list, or a package that one on its list depends on.
        /// </summary>
        Listed,

        /// <summary>
        /// The project itself, or no assembly.
        /// </summary>
        Own,

        /// <summary>
        /// .NET, the framework <see cref="_dotNetFramework"/>.
        /// </summary>
        DotNet,

        /// <summary>
        /// Anything else, which fails.
        /// </summary>
        Unlisted,
    }

    /// <summary>
    /// Yields each project, package and framework reference and each name and expression of the layers' projects, the
    /// verdicts of the checks of UI code on the UI projects' tracked files and markup, the verdicts on the tracked
    /// markup, each name and expression of the tool's project and each project the Debug lists describe, with its
    /// file, line and text, and whether it keeps to the rule. Yields one failing item for each condition a test folder
    /// breaks, and one more when no project has a list as the workflows publish it.
    /// </summary>
    public static IEnumerable<Verdict> Check(Projects projects) {
        List<TrackedTree> files = [.. projects.TrackedTrees()];
        ILookup<string, TrackedTree> byProject = files.ToLookup(file => file.Model.Compilation.AssemblyName ?? "");
        List<TrackedTree> uiFiles = [.. _uiProjects.SelectMany(project => byProject[project])];
        List<MarkupReference> markup = [.. projects.TrackedMarkup
            .SelectMany(file => Markup.References(file.Path, file.Compilation))];
        ILookup<string, MarkupReference> markupByProject =
            markup.ToLookup(reference => reference.Compilation.AssemblyName ?? "");
        var compiled = projects.Compiled.ToDictionary(project => project.Name);
        ILookup<string, EvaluatedProject> evaluated =
            projects.EvaluatedProjects.ToLookup(project => Path.GetFileNameWithoutExtension(project.ProjectFile));
        HashSet<string> globalPackages = GlobalPackages();
        HashSet<string> known = [
            .. _layerProjects.Select(layer => layer.Project),
            _tool,
            .. projects.Descriptions
                .Where(project => _testFolders.Any(folder => FullPathLiesIn(project.Folder, folder)))
                .Select(project => Path.GetFileNameWithoutExtension(project.Output)),
        ];
        return [
            .. _layerProjects.SelectMany(layer => layer.Judge(compiled, byProject[layer.Project],
                markupByProject[layer.Project], ReferencedProjects(evaluated[layer.Project]), globalPackages)),
            .. UIParts.Check(uiFiles, _uiProjects.SelectMany(project => markupByProject[project]), _presentation),
            .. UIConditions.Check(uiFiles, _presentation),
            .. MarkupVerdicts(projects, markup),
            .. byProject[_tool].SelectMany(file => Judged(file.Tree)
                .Select(node => ($"{Describe(node)} resolves to Avalonia", !UsesAvalonia(file.Model, node)))),
            .. compiled.Keys.Order(StringComparer.Ordinal)
                .Select(name => ($"{name}: a project in no layer, not the C# rules tool and not in a test folder",
                    known.Contains(name))),
            .. TestFolderVerdicts(projects, files),
            .. ScriptProjectVerdicts(projects, evaluated, globalPackages),
            .. SolutionVerdicts(evaluated),
        ];
    }

    /// <summary>
    /// The assembly names of the projects that the evaluated ProjectReference items of a project name in any of its
    /// configurations, each once, taken from the names of their project files.
    /// </summary>
    private static IEnumerable<string> ReferencedProjects(IEnumerable<EvaluatedProject> evaluated) => evaluated
        .SelectMany(project => project.References)
        .Select(reference => Path.GetFileNameWithoutExtension(reference))
        .Distinct();

    /// <summary>
    /// The ids of the packages that <see cref="_packagesFile"/> gives every project as a GlobalPackageReference,
    /// compared without case.
    /// </summary>
    private static HashSet<string> GlobalPackages() => [
        with(StringComparer.OrdinalIgnoreCase),
        .. XDocument.Load(_packagesFile).Descendants("GlobalPackageReference")
            .Select(package => (string?)package.Attribute("Include") ?? ""),
    ];

    /// <summary>
    /// Yields, for each project of <see cref="_scriptProjects"/>, one failing item when csharp_projects.sh did not
    /// describe it, and otherwise the verdicts of <see cref="ScriptReferenceVerdicts"/> with the projects that its
    /// evaluated ProjectReference items name, leaving out the given global packages.
    /// </summary>
    private static IEnumerable<Verdict> ScriptProjectVerdicts(Projects projects,
        ILookup<string, EvaluatedProject> evaluated, IReadOnlySet<string> globalPackages) {
        var described = projects.ScriptProjects.ToDictionary(project => project.Name);
        return _scriptProjects.SelectMany(name => described.TryGetValue(name, out ScriptProject project)
            ? ScriptReferenceVerdicts(project, ReferencedProjects(evaluated[name]), globalPackages)
            : [($"{name}: a project without C# that csharp_projects.sh did not describe", false)]);
    }

    /// <summary>
    /// Yields whether the project without C# compiles no tracked C# file, and one failing item for each project,
    /// package and framework that its restore wrote into its assets file, but the given global packages, and for each
    /// other of the given projects that its evaluated ProjectReference items name. Yields one failing item alone when
    /// its assets file does not exist.
    /// </summary>
    private static IEnumerable<Verdict> ScriptReferenceVerdicts(ScriptProject project,
        IEnumerable<string> referencedProjects, IReadOnlySet<string> globalPackages) {
        if (!File.Exists(project.AssetsFile)) {
            return [($"{project.Name}: no assets file at {project.AssetsFile}", false)];
        }

        var assets = Assets.Read(project.AssetsFile, globalPackages);
        string projectFile = Relative(assets.ProjectFile);
        return [
            ($"{projectFile}: {project.TrackedCompileItems} tracked C# files in a project without C#",
                project.TrackedCompileItems == 0),
            .. assets.Projects.Union(referencedProjects).Concat(assets.Packages).Concat(assets.Frameworks)
                .Select(name => ($"{projectFile}: a reference to {name} in a project without C#", false)),
        ];
    }

    /// <summary>
    /// Yields each project of the solution file with whether its project file is that of a project of the layers or of
    /// a project without C#, and each of those project files with whether the solution file names it, all compared as
    /// full paths. Yields one failing item for each of those projects whose project file csharp_projects.sh did not
    /// evaluate.
    /// </summary>
    private static IEnumerable<Verdict> SolutionVerdicts(ILookup<string, EvaluatedProject> evaluated) {
        List<string> names = [.. _layerProjects.Select(layer => layer.Project), .. _scriptProjects];
        HashSet<string> intended =
            [.. names.SelectMany(name => evaluated[name]).Select(project => project.ProjectFile)];
        HashSet<string> listed = [.. XDocument.Load(_solutionFile).Descendants("Project")
            .Select(project => Path.GetFullPath(Path.Join(Environment.CurrentDirectory,
                ((string?)project.Attribute("Path") ?? "").Replace('\\', '/'))))];
        return [
            .. names.Where(name => !evaluated[name].Any()).Select(name => (
                $"{name}: a project of the layers or without C# whose project file csharp_projects.sh did not evaluate",
                false)),
            .. listed.Order(StringComparer.Ordinal).Select(path => (
                $"{_solutionFile}: the project {Relative(path)}, in no layer and not a project without C#",
                intended.Contains(path))),
            .. intended.Order(StringComparer.Ordinal).Select(path => (
                $"{_solutionFile}: no entry for {Relative(path)}, a project of the layers or without C#",
                listed.Contains(path))),
        ];
    }

    /// <summary>
    /// Prints how many references the rule read in how many tracked markup files. Yields each reference once with
    /// whether it resolves to a namespace, type or member, each tracked markup file with whether a project compiles it
    /// as Avalonia markup, and one failing item when tracked markup files exist but hold no reference.
    /// </summary>
    private static List<Verdict> MarkupVerdicts(Projects projects, IReadOnlyList<MarkupReference> markup) {
        HashSet<string> judged = [.. projects.TrackedMarkup.Select(file => file.Path)];
        Console.WriteLine($"{markup.Count} references of markup read in {judged.Count} of "
            + $"{projects.MarkupFiles.Count} tracked markup files.");
        List<Verdict> verdicts = [
            .. markup.Select(reference => ($"{reference.Location} resolves to no namespace, type or member",
                reference.Symbols.Count > 0)).Distinct(),
            .. projects.MarkupFiles.Select(file => ($"{file}: markup that no project compiles as Avalonia markup, so "
                + "the rule cannot judge it", judged.Contains(file))),
        ];

        if (projects.MarkupFiles.Count > 0 && markup.Count == 0) {
            verdicts.Add(("No reference in the tracked markup, so a pass on markup would mean nothing", false));
        }

        return verdicts;
    }

    /// <summary>
    /// Prints how many files of each test folder the rule left out and on how many lists it judged the test folders.
    /// Yields one failing item for each condition a test folder breaks, and one more when no project has a list as
    /// the workflows publish it.
    /// </summary>
    private static List<Verdict> TestFolderVerdicts(Projects projects, IReadOnlyList<TrackedTree> files) {
        Dictionary<string, int> leftOut = _testFolders.ToDictionary(folder => folder,
            folder => files.Count(file => file.Tree.FilePath.StartsWith(folder, StringComparison.Ordinal)));
        leftOut.Select(entry => $"{entry.Value} files of the test folder {entry.Key} left out.").ToList()
            .ForEach(Console.WriteLine);
        List<ProjectDescription> lists = [.. projects.Descriptions, .. projects.PublishDescriptions];
        Console.WriteLine($"The test folders judged on {projects.Descriptions.Count} Debug lists and "
            + $"{projects.PublishDescriptions.Count} publish lists.");
        List<Verdict> verdicts = [.. leftOut.SelectMany(entry => BrokenConditions(entry.Key, entry.Value, lists))
            .Select(failure => (failure, false))];

        if (projects.PublishDescriptions.Count == 0) {
            verdicts.Add(("No publish list, so the test folders were judged on the Debug lists alone", false));
        }

        return verdicts;
    }

    /// <summary>
    /// A failure line for each condition that the test folder breaks, given the number of tracked C# files in it.
    /// </summary>
    private static IEnumerable<string> BrokenConditions(string folder, int fileCount,
        IReadOnlyList<ProjectDescription> projects) {
        List<string> failures = [.. NamedAsItems(folder, projects), .. ReferencedOutputs(folder, projects)];
        string fullFolder = Path.GetFullPath(folder);

        if (!FullPathLiesIn(fullFolder, _checksFolder) || FullPathIsFolder(fullFolder, _checksFolder)) {
            failures.Insert(0, $"{folder}: a test folder that does not lie below {_checksFolder}");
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
        HashSet<string> outputs = [.. projects.Where(project => FullPathLiesIn(project.Folder, folder))
            .Select(project => project.Output)];
        return projects.Where(project => !_testFolders.Any(testFolder => FullPathLiesIn(project.Folder, testFolder)))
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
        ISymbol?[] resolved = [Symbols.Named(model, node), .. Symbols.Types(model, node)];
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
        _ => OutermostNamespace(symbol as INamespaceSymbol ?? symbol.ContainingNamespace) == _avaloniaNamespace,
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

    /// <summary>
    /// The assemblies a symbol lies in: that of the symbol, and those of the element type of an array or pointer and of
    /// the type arguments of a generic type or method. None for no symbol.
    /// </summary>
    private static IEnumerable<IAssemblySymbol?> Assemblies(ISymbol? symbol) => symbol switch {
        null => [],
        IArrayTypeSymbol array => Assemblies(array.ElementType),
        IPointerTypeSymbol pointer => Assemblies(pointer.PointedAtType),
        INamedTypeSymbol named => [named.ContainingAssembly, .. named.TypeArguments.SelectMany(Assemblies)],
        IMethodSymbol method => [method.ContainingAssembly, .. method.TypeArguments.SelectMany(Assemblies)],
        _ => [symbol.ContainingAssembly],
    };

    /// <summary>
    /// One project of a layer with the projects, packages and frameworks on its list.
    /// </summary>
    /// <param name="project">The project's assembly name.</param>
    /// <param name="projects">The assembly names of the projects it may refer to.</param>
    /// <param name="packages">The ids of the packages it may refer to.</param>
    /// <param name="frameworks">The names of the frameworks besides .NET it may refer to.</param>
    private sealed class Layer(string project, IReadOnlyList<string> projects, IReadOnlyList<string> packages,
        IReadOnlyList<string> frameworks) {
        /// <summary>
        /// The project's assembly name.
        /// </summary>
        public string Project { get; } = project;

        /// <summary>
        /// Yields each project, package and framework reference of the project and each name and expression of its
        /// tracked files and each reference of its tracked markup, with its file, line and text, and whether it keeps
        /// to the list. The project references are those of its assets file and the given projects that its evaluated
        /// ProjectReference items name, each once. Prints the projects it refers to and how many names, expressions
        /// and references resolve into the list, and yields one more failing item when none does. Yields one failing
        /// item alone when csharp_projects.sh did not describe the project or its restore wrote no assets file. The
        /// package references leave out the given global packages.
        /// </summary>
        public IEnumerable<Verdict> Judge(IReadOnlyDictionary<string, CompiledProject> compiled,
            IEnumerable<TrackedTree> files, IEnumerable<MarkupReference> markup,
            IEnumerable<string> referencedProjects, IReadOnlySet<string> globalPackages) {
            if (!compiled.TryGetValue(Project, out CompiledProject described)) {
                return [($"{Project}: a project of the layers that csharp_projects.sh did not describe", false)];
            }

            if (!File.Exists(described.AssetsFile)) {
                return [($"{Project}: no assets file at {described.AssetsFile}", false)];
            }

            var assets = Assets.Read(described.AssetsFile, globalPackages);
            List<string> referenced = [.. assets.Projects.Union(referencedProjects).Order(StringComparer.Ordinal)];
            Console.WriteLine(referenced.Count == 0
                ? $"{Project} refers to no project."
                : $"{Project} refers to the projects {string.Join(", ", referenced)}.");
            AllowedAssemblies allowed = new(projects, assets.Closure(packages), frameworks, described);
            List<(string Text, List<(string Name, Reach Reach)> Origins)> names = [.. files
                .SelectMany(file => Judged(file.Tree)
                    .Select(node => (Describe(node), allowed.Origins(file.Model.Compilation,
                        [Symbols.Named(file.Model, node), .. Symbols.Types(file.Model, node)]).Distinct().ToList())))
                .Concat(markup.Select(reference => (reference.Location,
                    allowed.Origins(reference.Compilation, reference.Symbols).Distinct().ToList())))];
            int listed = names.Count(name => name.Origins.Any(origin => origin.Reach == Reach.Listed));
            Console.WriteLine($"{listed} names, expressions and markup references of {Project} resolve into its list.");
            string projectFile = Relative(assets.ProjectFile);
            List<Verdict> verdicts = [
                .. referenced.Select(name => (
                    $"{projectFile}: a reference to the project {name}, off the list of {Project}",
                    projects.Contains(name))),
                .. assets.Packages.Select(name => (
                    $"{projectFile}: a reference to the package {name}, off the list of {Project}",
                    packages.Contains(name, StringComparer.OrdinalIgnoreCase))),
                .. assets.Frameworks.Where(name => name != _dotNetFramework).Select(name => (
                    $"{projectFile}: a reference to the framework {name}, off the list of {Project}",
                    frameworks.Contains(name))),
                .. names.Select(name => NameVerdict(name.Text, name.Origins)),
            ];

            if (listed == 0) {
                verdicts.Add(($"{Project}: no name or expression resolves into its list, so a pass would mean nothing",
                    false));
            }

            return verdicts;
        }

        /// <summary>
        /// The failure line of a name or expression, which lists where it resolves off the list, and whether it
        /// resolves nowhere off the list.
        /// </summary>
        private Verdict NameVerdict(string text, IReadOnlyList<(string Name, Reach Reach)> origins) {
            List<string> outside = [.. origins.Where(origin => origin.Reach == Reach.Unlisted)
                .Select(origin => origin.Name)
                .Distinct()];
            return ($"{text} resolves into {string.Join(" and ", outside)}, off the list of {Project}",
                outside.Count == 0);
        }
    }

    /// <summary>
    /// The assemblies that the code of a layer's project may name: .NET's, its own, those of the projects and
    /// frameworks on its list and those of the packages on its list with the packages they depend on.
    /// </summary>
    /// <param name="projects">The assembly names of the projects on the list.</param>
    /// <param name="packages">The ids of the packages on the list and of the packages they depend on.</param>
    /// <param name="frameworks">The names of the frameworks besides .NET on the list.</param>
    /// <param name="described">The project's references as csharp_projects.sh described them.</param>
    private sealed class AllowedAssemblies(IReadOnlyList<string> projects, IReadOnlySet<string> packages,
        IReadOnlyList<string> frameworks, CompiledProject described) {
        /// <summary>
        /// Where the symbols lie that a name, expression or markup reference resolves to, such as the symbol of a name
        /// and the type and converted type of an expression, each with how the project compiled in
        /// <paramref name="compilation"/> reaches it. A namespace lies in the assembly of the best reach among those
        /// that declare it.
        /// </summary>
        public IEnumerable<(string Name, Reach Reach)> Origins(Compilation compilation,
            IEnumerable<ISymbol?> resolved) => resolved.SelectMany(symbol => SymbolOrigins(compilation, symbol));

        /// <summary>
        /// Where one symbol lies, with how the project compiled in <paramref name="compilation"/> reaches it: a
        /// namespace in the assembly of the best reach among those that declare it, anything else in each of the
        /// assemblies of <see cref="Assemblies"/>.
        /// </summary>
        private IEnumerable<(string Name, Reach Reach)> SymbolOrigins(Compilation compilation, ISymbol? symbol) =>
            symbol is INamespaceSymbol space
                ? [space.ConstituentNamespaces.Select(part => Origin(compilation, part.ContainingAssembly))
                    .MinBy(origin => origin.Reach)]
                : Assemblies(symbol).Select(assembly => Origin(compilation, assembly));

        /// <summary>
        /// The place an assembly comes from, as a failure line names it, and how the project compiled in
        /// <paramref name="compilation"/> reaches it.
        /// </summary>
        private (string Name, Reach Reach) Origin(Compilation compilation, IAssemblySymbol? assembly) =>
            assembly == null || SymbolEqualityComparer.Default.Equals(assembly, compilation.Assembly)
                ? ("the project itself", Reach.Own)
                : compilation.GetMetadataReference(assembly) switch {
                    CompilationReference { Compilation.AssemblyName: string name } =>
                        ($"the project {name}", projects.Contains(name) ? Reach.Listed : Reach.Unlisted),
                    PortableExecutableReference { FilePath: string path }
                        when described.Frameworks.TryGetValue(path, out string? framework) =>
                        FrameworkOrigin(framework),
                    PortableExecutableReference { FilePath: string path }
                        when described.Packages.TryGetValue(path, out string? package) =>
                        ($"the package {package}", packages.Contains(package) ? Reach.Listed : Reach.Unlisted),
                    _ => ($"the assembly {assembly.Name}", Reach.Unlisted),
                };

        /// <summary>
        /// The place a reference from the framework comes from, as a failure line names it, and how the project
        /// reaches it.
        /// </summary>
        private (string Name, Reach Reach) FrameworkOrigin(string framework) => framework == _dotNetFramework
            ? (".NET", Reach.DotNet)
            : ($"the framework {framework}", frameworks.Contains(framework) ? Reach.Listed : Reach.Unlisted);
    }

    /// <summary>
    /// What a project's restore wrote into its assets file: the project file, the projects, packages and frameworks the
    /// project refers to itself, without the packages that the SDK adds by itself and the global packages, and the
    /// packages each package depends on.
    /// </summary>
    /// <param name="projectFile">The full path of the project file.</param>
    /// <param name="projects">The assembly names of the projects it refers to.</param>
    /// <param name="packages">The ids of the packages it refers to.</param>
    /// <param name="frameworks">The names of the frameworks it refers to.</param>
    /// <param name="dependencies">The ids of the packages each package depends on, by package id.</param>
    private sealed class Assets(string projectFile, IReadOnlyList<string> projects, IReadOnlyList<string> packages,
        IReadOnlyList<string> frameworks, ILookup<string, string> dependencies) {
        /// <summary>
        /// The full path of the project file.
        /// </summary>
        public string ProjectFile { get; } = projectFile;

        /// <summary>
        /// The assembly names of the projects the project refers to, each its project file's name.
        /// </summary>
        public IReadOnlyList<string> Projects { get; } = projects;

        /// <summary>
        /// The ids of the packages the project refers to, without those the SDK adds by itself and the global packages.
        /// </summary>
        public IReadOnlyList<string> Packages { get; } = packages;

        /// <summary>
        /// The names of the frameworks the project refers to, .NET's included.
        /// </summary>
        public IReadOnlyList<string> Frameworks { get; } = frameworks;

        /// <summary>
        /// Reads the assets file at the path, leaving out the references to the given global packages, which
        /// Directory.Packages.props gives every project.
        /// </summary>
        public static Assets Read(string path, IReadOnlySet<string> globalPackages) {
            JsonElement root = JsonDocument.Parse(File.ReadAllText(path)).RootElement;
            JsonElement project = root.GetProperty("project");
            JsonElement restore = project.GetProperty("restore");
            return new(restore.GetProperty("projectPath").GetString()!,
                [.. InFrameworks(restore, "projectReferences")
                    .Select(reference => Path.GetFileNameWithoutExtension(reference.Name))
                    .Distinct()
                    .Order(StringComparer.Ordinal)],
                [.. InFrameworks(project, "dependencies")
                    .Where(dependency => !IsAutoReferenced(dependency.Value)
                        && !globalPackages.Contains(dependency.Name))
                    .Select(dependency => dependency.Name)
                    .Distinct(StringComparer.OrdinalIgnoreCase)
                    .Order(StringComparer.Ordinal)],
                [.. InFrameworks(project, "frameworkReferences")
                    .Select(framework => framework.Name)
                    .Distinct()
                    .Order(StringComparer.Ordinal)],
                Properties(root, "targets")
                    .SelectMany(target => target.Value.EnumerateObject())
                    .Where(library => IsPackage(library.Value))
                    .SelectMany(library => Properties(library.Value, "dependencies")
                        .Select(dependency => (Package: library.Name.Split('/')[0], Dependency: dependency.Name)))
                    .ToLookup(pair => pair.Package, pair => pair.Dependency, StringComparer.OrdinalIgnoreCase));
        }

        /// <summary>
        /// The given packages and every package they depend on, directly or through others, compared without case.
        /// </summary>
        public HashSet<string> Closure(IEnumerable<string> roots) {
            HashSet<string> reached = [with(StringComparer.OrdinalIgnoreCase)];
            Queue<string> pending = new(roots);

            while (pending.TryDequeue(out string? package)) {
                if (reached.Add(package)) {
                    dependencies[package].ToList().ForEach(pending.Enqueue);
                }
            }

            return reached;
        }

        /// <summary>
        /// The properties of the object named <paramref name="name"/> in each target framework of the section.
        /// </summary>
        private static IEnumerable<JsonProperty> InFrameworks(JsonElement section, string name) =>
            Properties(section, "frameworks").SelectMany(framework => Properties(framework.Value, name));

        /// <summary>
        /// The properties of the object named <paramref name="name"/> in the element, none when it has no such object.
        /// </summary>
        private static IEnumerable<JsonProperty> Properties(JsonElement element, string name) =>
            element.TryGetProperty(name, out JsonElement value) ? value.EnumerateObject() : [];

        /// <summary>
        /// True when the SDK added the package reference by itself.
        /// </summary>
        private static bool IsAutoReferenced(JsonElement dependency) =>
            dependency.TryGetProperty("autoReferenced", out JsonElement marked) && marked.GetBoolean();

        /// <summary>
        /// True when the library of a target is a package, not a project.
        /// </summary>
        private static bool IsPackage(JsonElement library) =>
            library.TryGetProperty("type", out JsonElement type) && type.GetString() == "package";
    }
}