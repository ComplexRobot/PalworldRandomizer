global using CompiledProject = (string Name, string AssetsFile,
    System.Collections.Generic.IReadOnlyDictionary<string, string> Packages,
    System.Collections.Generic.IReadOnlyDictionary<string, string> Frameworks);
global using EvaluatedProject = (string ProjectFile, System.Collections.Generic.IReadOnlyList<string> References);
global using ProjectDescription =
    (string Folder, string Output, string Configuration, System.Collections.Generic.IReadOnlyList<string> Items);
global using ScriptProject = (string Name, string AssetsFile, int TrackedCompileItems);
global using TrackedTree = (Microsoft.CodeAnalysis.SyntaxTree Tree, Microsoft.CodeAnalysis.SemanticModel Model);
using System.Diagnostics.CodeAnalysis;
using System.Reflection;
using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Diagnostics;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The projects that csharp_projects.sh described, one JSON file each, compiled with their source generators and
/// without a build. A tracked file keeps the path of the file list as its tree's path, so the failure lines name it as
/// the syntax rules do. A reference to the output of another of the projects is that project's compilation. The
/// projects that csharp_projects.sh described in its publish folder are only read, not compiled, and so are the
/// projects without C# that it described in the folder <see cref="ScriptProjectsFolder"/> below its projects folder.
/// The project references that it evaluated in the folder <see cref="_evaluatedReferencesFolder"/> below each folder
/// are only read. Each tracked markup file that a project compiles as Avalonia markup is kept with that project's
/// compilation.
/// </summary>
/// <param name="compilations">The compilations, each after the compilations it references.</param>
/// <param name="trackedFiles">The paths of the file list.</param>
/// <param name="problems">What makes the compilations unfit to judge the files.</param>
/// <param name="descriptions">
/// Each project's folder, output path, configuration with its publish profile if any and the full paths of all its
/// items.
/// </param>
/// <param name="publishDescriptions">The same for each project as the workflows publish it.</param>
/// <param name="compiled">
/// Each compiled project's name, the path of the assets file its restore wrote and where its references came from.
/// </param>
/// <param name="trackedMarkup">
/// Each tracked markup file that a project compiles as Avalonia markup, by the path of the file list, with the
/// project's compilation, once for each project that compiles it.
/// </param>
/// <param name="markupFiles">The paths of the tracked markup files of the file list.</param>
/// <param name="scriptProjects">
/// Each project without C# with the path of the assets file its restore wrote and the number of tracked files among
/// its Compile items.
/// </param>
/// <param name="evaluatedProjects">
/// Each project file that csharp_projects.sh evaluated, once for each configuration, with the full paths of the project
/// files that its ProjectReference items name.
/// </param>
internal sealed class Projects(IReadOnlyList<CSharpCompilation> compilations, IReadOnlySet<string> trackedFiles,
    IReadOnlyList<string> problems, IReadOnlyList<ProjectDescription> descriptions,
    IReadOnlyList<ProjectDescription> publishDescriptions, IReadOnlyList<CompiledProject> compiled,
    IReadOnlyList<(string Path, Compilation Compilation)> trackedMarkup, IReadOnlyList<string> markupFiles,
    IReadOnlyList<ScriptProject> scriptProjects, IReadOnlyList<EvaluatedProject> evaluatedProjects) {
    /// <summary>
    /// The folder below the projects folder where csharp_projects.sh describes the projects without C#.
    /// </summary>
    public const string ScriptProjectsFolder = "scripts";

    /// <summary>
    /// The folder below the projects folder and below the publish folder where csharp_projects.sh writes the project
    /// references it evaluated.
    /// </summary>
    private const string _evaluatedReferencesFolder = "references";

    /// <summary>
    /// The item type of the projects a project refers to.
    /// </summary>
    private const string _projectReferenceItem = "ProjectReference";

    /// <summary>
    /// The property that holds the path of a project's output assembly.
    /// </summary>
    private const string _targetPathProperty = "TargetPath";

    /// <summary>
    /// The property that holds the path of the assets file that a project's restore wrote.
    /// </summary>
    private const string _assetsFileProperty = "ProjectAssetsFile";

    /// <summary>
    /// The item type of the C# files a project compiles.
    /// </summary>
    private const string _compileItem = "Compile";

    /// <summary>
    /// The item type of the Avalonia markup files a project compiles.
    /// </summary>
    private const string _avaloniaXamlItem = "AvaloniaXaml";

    /// <summary>
    /// The item type of the assemblies a project references, with reference assemblies where they exist.
    /// </summary>
    private const string _referenceItem = "ReferencePathWithRefAssemblies";

    /// <summary>
    /// The item type of the files a project hands to its source generators.
    /// </summary>
    private const string _additionalFilesItem = "AdditionalFiles";

    /// <summary>
    /// The metadata of an item that holds its full path.
    /// </summary>
    private const string _fullPathMetadata = "FullPath";

    /// <summary>
    /// The metadata of an AdditionalFiles item that names the item group it came from.
    /// </summary>
    private const string _sourceItemGroupMetadata = "SourceItemGroup";

    /// <summary>
    /// The metadata of a reference that names the package it came from.
    /// </summary>
    private const string _packageMetadata = "NuGetPackageId";

    /// <summary>
    /// The metadata of a reference that names the framework it came from.
    /// </summary>
    private const string _frameworkMetadata = "FrameworkReferenceName";

    /// <summary>
    /// The folder of the C# files that both the desktop and the browser project compile, relative to the root of the
    /// repo.
    /// </summary>
    private const string _sharedAvaloniaFolder = "PalworldRandomizer.Avalonia/";

    /// <summary>
    /// The assembly names of the projects that compile the files of <see cref="_sharedAvaloniaFolder"/>, in ordinal
    /// order.
    /// </summary>
    private static readonly string[] _sharedAvaloniaProjects =
        ["PalworldRandomizer.Browser", "PalworldRandomizer.Desktop"];

    /// <summary>
    /// The errors of the compilations and of the source generators, the tracked C# files that are not in exactly one
    /// project, except a file of <see cref="_sharedAvaloniaFolder"/> in exactly the projects of
    /// <see cref="_sharedAvaloniaProjects"/>, the project files without a Compile item and the references that are
    /// missing. Any of them makes the compilations unfit to judge the files.
    /// </summary>
    public IReadOnlyList<string> Problems { get; } = problems;

    /// <summary>
    /// Each project as csharp_projects.sh described it: its folder, the path of its output assembly, the configuration
    /// MSBuild listed it under and the full paths of its items of every type the script asked for.
    /// </summary>
    public IReadOnlyList<ProjectDescription> Descriptions { get; } = descriptions;

    /// <summary>
    /// The same as <see cref="Descriptions"/> for each project as csharp_projects.sh described it in its publish
    /// folder, in Release and with each publish profile. None when the tool got no publish folder.
    /// </summary>
    public IReadOnlyList<ProjectDescription> PublishDescriptions { get; } = publishDescriptions;

    /// <summary>
    /// Each compiled project's assembly name, the path of the assets file its restore wrote, and the id of the package
    /// or the name of the framework that each of its references came from, by full path.
    /// </summary>
    public IReadOnlyList<CompiledProject> Compiled { get; } = compiled;

    /// <summary>
    /// Each tracked markup file that a project compiles as Avalonia markup, by the path of the file list, with the
    /// project's compilation, once for each project that compiles it.
    /// </summary>
    public IReadOnlyList<(string Path, Compilation Compilation)> TrackedMarkup { get; } = trackedMarkup;

    /// <summary>
    /// The paths of the tracked markup files of the file list, whether a project compiles them or not.
    /// </summary>
    public IReadOnlyList<string> MarkupFiles { get; } = markupFiles;

    /// <summary>
    /// Each project without C# that csharp_projects.sh described in <see cref="ScriptProjectsFolder"/>: its assembly
    /// name, the path of the assets file its restore wrote and the number of tracked files among its Compile items.
    /// </summary>
    public IReadOnlyList<ScriptProject> ScriptProjects { get; } = scriptProjects;

    /// <summary>
    /// Each project file that csharp_projects.sh evaluated in Debug and, given a publish folder, as the workflows
    /// publish it: its full path and the full paths of the project files that its ProjectReference items name as
    /// MSBuild evaluates them, whatever their ReferenceOutputAssembly and before a target adds the projects that those
    /// refer to.
    /// </summary>
    public IReadOnlyList<EvaluatedProject> EvaluatedProjects { get; } = evaluatedProjects;

    /// <summary>
    /// Reads the JSON files in the folder and compiles each project after the projects it references, and keeps the
    /// tracked markup files among its Avalonia markup with its compilation. Reads the JSON files in the publish
    /// folder, when one is given, without compiling them.
    /// </summary>
    public static Projects Load(string folder, IReadOnlyCollection<string> files,
        IReadOnlyList<string> markupFiles, string? publishFolder) {
        var tracked = files.ToDictionary(Path.GetFullPath, file => file);
        var trackedMarkup = markupFiles.ToDictionary(Path.GetFullPath, file => file);
        List<string> problems = [];
        Dictionary<string, CSharpCompilation> byTarget = [];
        List<CSharpCompilation> compilations = [];
        List<CompiledProject> compiled = [];
        List<(string Path, Compilation Compilation)> markup = [];
        List<JsonElement> projects = ReadProjectFiles(folder, problems);

        foreach (JsonElement project in InReferenceOrder(projects)) {
            CSharpCompilation compilation =
                RunGenerators(project, Compile(project, tracked, byTarget, problems), problems);
            byTarget[Property(project, _targetPathProperty)] = compilation;
            compilations.Add(compilation);
            compiled.Add(ReferenceSources(project, compilation.AssemblyName ?? ""));
            markup.AddRange(Items(project, _avaloniaXamlItem).Where(trackedMarkup.ContainsKey)
                .Select(path => (trackedMarkup[path], (Compilation)compilation)));
        }

        problems.AddRange(Errors(compilations.SelectMany(compilation => compilation.GetDiagnostics())));
        problems.AddRange(NotInOneProject(files, compilations));
        List<JsonElement> published = publishFolder == null ? [] : ReadProjectFiles(publishFolder, problems);
        List<JsonElement> scripts = ReadScriptProjectFiles(Path.Combine(folder, ScriptProjectsFolder));
        List<EvaluatedProject> evaluated = [.. ReadEvaluatedProjects(folder, problems),
            .. publishFolder == null ? [] : ReadEvaluatedProjects(publishFolder, problems)];
        return new(compilations, files.ToHashSet(), problems, [.. projects.Select(Describe)],
            [.. published.Select(Describe)], compiled, markup, markupFiles,
            [.. scripts.Select(project => DescribeScriptProject(project, tracked))], evaluated);
    }

    /// <summary>
    /// Each project that csharp_projects.sh evaluated in the folder <see cref="_evaluatedReferencesFolder"/> below the
    /// given folder. Adds a problem when that folder is missing or holds none.
    /// </summary>
    private static List<EvaluatedProject> ReadEvaluatedProjects(string folder, List<string> problems) {
        string referencesFolder = Path.Combine(folder, _evaluatedReferencesFolder);
        List<EvaluatedProject> evaluated = Directory.Exists(referencesFolder)
            ? [.. Directory.GetFiles(referencesFolder, "*.json").Order(StringComparer.Ordinal)
                .Select(path => EvaluatedProjectOf(JsonDocument.Parse(File.ReadAllText(path)).RootElement))]
            : [];

        if (evaluated.Count == 0) {
            problems.Add($"{referencesFolder}: no evaluated project references of csharp_projects.sh");
        }

        return evaluated;
    }

    /// <summary>
    /// The full path of the evaluated project file and the full paths of the project files that its ProjectReference
    /// items name, each once.
    /// </summary>
    private static EvaluatedProject EvaluatedProjectOf(JsonElement project) => (
        Property(project, "MSBuildProjectFullPath"),
        [.. Items(project, _projectReferenceItem).Select(Path.GetFullPath).Distinct()]);

    /// <summary>
    /// The JSON files in the folder, none when the folder does not exist.
    /// </summary>
    private static List<JsonElement> ReadScriptProjectFiles(string folder) => Directory.Exists(folder)
        ? [.. Directory.GetFiles(folder, "*.json").Order(StringComparer.Ordinal)
            .Select(path => JsonDocument.Parse(File.ReadAllText(path)).RootElement)]
        : [];

    /// <summary>
    /// The assembly name of the project without C#, the path of the assets file its restore wrote and the number of
    /// tracked files among its Compile items. A file that the SDK generates is not tracked and is not counted.
    /// </summary>
    private static ScriptProject DescribeScriptProject(JsonElement project,
        IReadOnlyDictionary<string, string> tracked) => (
        Path.GetFileNameWithoutExtension(Property(project, _targetPathProperty)),
        Property(project, _assetsFileProperty),
        Items(project, _compileItem).Count(tracked.ContainsKey));

    /// <summary>
    /// The project's assembly name, the path of the assets file its restore wrote, the id of the package that each of
    /// its references from a package came from, and the name of the framework that each of its references from a
    /// framework came from, by full path.
    /// </summary>
    private static CompiledProject ReferenceSources(JsonElement project, string name) {
        List<JsonElement> references = [.. ItemElements(project, _referenceItem).DistinctBy(ItemPath)];
        return (name, Property(project, _assetsFileProperty),
            references.Where(item => Metadata(item, _frameworkMetadata).Length == 0)
                .Where(item => Metadata(item, _packageMetadata).Length > 0)
                .ToDictionary(ItemPath, item => Metadata(item, _packageMetadata)),
            references.Where(item => Metadata(item, _frameworkMetadata).Length > 0)
                .ToDictionary(ItemPath, item => Metadata(item, _frameworkMetadata)));
    }

    /// <summary>
    /// The project's folder, the path of its output assembly, its configuration followed by the name of the publish
    /// profile it imported from its own folder if any, and the full paths of its items of every type.
    /// </summary>
    private static ProjectDescription Describe(JsonElement project) => (
        Property(project, "MSBuildProjectDirectory"),
        Property(project, _targetPathProperty),
        Property(project, "WebPublishProfileFile") is { Length: > 0 } profile
            ? $"{Property(project, "Configuration")} with the publish profile "
                + Path.GetFileNameWithoutExtension(profile)
            : Property(project, "Configuration"),
        project.GetProperty("Items").EnumerateObject()
            .SelectMany(type => type.Value.EnumerateArray())
            .Select(ItemPath)
            .ToList());

    /// <summary>
    /// Each tracked file with the semantic model of the compilation it is in.
    /// </summary>
    public IEnumerable<TrackedTree> TrackedTrees() => compilations
        .SelectMany(compilation => compilation.SyntaxTrees
            .Where(tree => trackedFiles.Contains(tree.FilePath))
            .Select(tree => (tree, compilation.GetSemanticModel(tree))));

    /// <summary>
    /// The JSON files in the folder that have a Compile item. Adds a problem for a folder without JSON files and for
    /// each file without a Compile item.
    /// </summary>
    private static List<JsonElement> ReadProjectFiles(string folder, List<string> problems) {
        string[] paths = Directory.Exists(folder)
            ? [.. Directory.GetFiles(folder, "*.json").Order(StringComparer.Ordinal)]
            : [];

        if (paths.Length == 0) {
            problems.Add($"{folder}: no project file of csharp_projects.sh");
        }

        ILookup<bool, (string Path, JsonElement Project)> byCompile = paths
            .Select(path => (Path: path, Project: JsonDocument.Parse(File.ReadAllText(path)).RootElement))
            .ToLookup(file => Items(file.Project, _compileItem).Any());
        problems.AddRange(byCompile[false].Select(file => $"{file.Path}: no {_compileItem} item"));
        return [.. byCompile[true].Select(file => file.Project)];
    }

    /// <summary>
    /// The projects, each after the projects whose output it references.
    /// </summary>
    private static List<JsonElement> InReferenceOrder(List<JsonElement> projects) {
        List<JsonElement> pending = [.. projects];
        List<JsonElement> ordered = [];

        while (pending.Count > 0) {
            HashSet<string> waiting = [.. pending.Select(project => Property(project, _targetPathProperty))];
            int next = pending.FindIndex(project => !Items(project, _referenceItem)
                .Any(reference => reference != Property(project, _targetPathProperty) && waiting.Contains(reference)));
            ordered.Add(pending[next]);
            pending.RemoveAt(next);
        }

        return ordered;
    }

    /// <summary>
    /// The compilation of the project's Compile items, parsed with its DefineConstants and language version, before
    /// the source generators ran. Adds a problem for each reference that neither exists nor is a compiled project.
    /// </summary>
    private static CSharpCompilation Compile(JsonElement project, IReadOnlyDictionary<string, string> tracked,
        IReadOnlyDictionary<string, CSharpCompilation> byTarget, List<string> problems) {
        CSharpParseOptions options = ParseOptions(project);
        List<SyntaxTree> trees = [.. Items(project, _compileItem)
            .Select(path => CSharpSyntaxTree.ParseText(
                ReadText(path), options, tracked.GetValueOrDefault(path, path)))];
        ILookup<bool, string> references = Items(project, _referenceItem)
            .ToLookup(path => byTarget.ContainsKey(path) || File.Exists(path));
        string name = Path.GetFileNameWithoutExtension(Property(project, _targetPathProperty));
        problems.AddRange(references[false].Select(path => $"{name}: the reference {path} is missing"));
        IEnumerable<MetadataReference> metadata = references[true]
            .Select(path => byTarget.TryGetValue(path, out CSharpCompilation? other)
                ? other.ToMetadataReference()
                : (MetadataReference)MetadataReference.CreateFromFile(path));
        return CSharpCompilation.Create(name, trees, metadata, new CSharpCompilationOptions(
            Property(project, "OutputType") == "Library"
                ? OutputKind.DynamicallyLinkedLibrary
                : OutputKind.ConsoleApplication,
            allowUnsafe: Property(project, "AllowUnsafeBlocks") == "true",
            nullableContextOptions: NullableContextOptions.Enable));
    }

    /// <summary>
    /// The DefineConstants and the language version of a project that MSBuild gave as JSON, as parse options.
    /// </summary>
    public static CSharpParseOptions ParseOptions(JsonElement project) => CSharpParseOptions.Default
        .WithLanguageVersion(
            LanguageVersionFacts.TryParse(Property(project, "LangVersion"), out LanguageVersion version)
                ? version
                : LanguageVersion.Default)
        .WithPreprocessorSymbols(
            Property(project, "DefineConstants").Split(';', StringSplitOptions.RemoveEmptyEntries));

    /// <summary>
    /// The compilation with the code that the source generators of the project's Analyzer items add, given its
    /// AdditionalFiles items and the editor config that MSBuild generated. Adds a problem for each error that a
    /// generator reports.
    /// </summary>
    private static CSharpCompilation RunGenerators(JsonElement project, CSharpCompilation compilation,
        List<string> problems) {
        AssemblyLoader loader = new();
        List<ISourceGenerator> generators = [.. Items(project, "Analyzer")
            .SelectMany(path => new AnalyzerFileReference(path, loader).GetGenerators(LanguageNames.CSharp))];
        var itemGroups = ItemElements(project, _additionalFilesItem)
            .ToDictionary(ItemPath, item => Metadata(item, _sourceItemGroupMetadata));
        string configPath = Property(project, "GeneratedMSBuildEditorConfigFile");
        OptionsProvider provider = new(File.Exists(configPath) ? File.ReadAllText(configPath) : "", itemGroups);
        IEnumerable<AdditionalText> additionalFiles = itemGroups.Keys.Select(path => new AdditionalFile(path));
        CSharpGeneratorDriver.Create(generators, additionalFiles, ParseOptions(project), provider)
            .RunGeneratorsAndUpdateCompilation(compilation, out Compilation updated, out var diagnostics);
        problems.AddRange(Errors(diagnostics));
        return (CSharpCompilation)updated;
    }

    /// <summary>
    /// The text of each diagnostic that is an error.
    /// </summary>
    public static IEnumerable<string> Errors(IEnumerable<Diagnostic> diagnostics) => diagnostics
        .Where(item => item.Severity == DiagnosticSeverity.Error)
        .Select(item => item.ToString());

    /// <summary>
    /// A line for each file of the list that is in no project or in more than one, except a file of
    /// <see cref="_sharedAvaloniaFolder"/> that is in exactly the projects of <see cref="_sharedAvaloniaProjects"/>.
    /// </summary>
    private static IEnumerable<string> NotInOneProject(IEnumerable<string> files,
        IEnumerable<CSharpCompilation> compilations) {
        ILookup<string, string> projects = compilations
            .SelectMany(compilation => compilation.SyntaxTrees
                .Select(tree => (tree.FilePath, Project: compilation.AssemblyName ?? "")))
            .ToLookup(entry => entry.FilePath, entry => entry.Project);
        return files.Where(file => projects[file].Count() != 1 && !IsSharedAvaloniaFile(file, projects[file]))
            .Select(file => $"{file}: in {projects[file].Count()} projects, not in exactly one");
    }

    /// <summary>
    /// True when <paramref name="file"/> lies in <see cref="_sharedAvaloniaFolder"/> and the projects that compile it
    /// are exactly those of <see cref="_sharedAvaloniaProjects"/>.
    /// </summary>
    private static bool IsSharedAvaloniaFile(string file, IEnumerable<string> projectNames) =>
        file.StartsWith(_sharedAvaloniaFolder, StringComparison.Ordinal)
        && projectNames.Order(StringComparer.Ordinal).SequenceEqual(_sharedAvaloniaProjects);

    /// <summary>
    /// The text of one of the properties that MSBuild gave for a project as JSON.
    /// </summary>
    public static string Property(JsonElement project, string name) =>
        project.GetProperty("Properties").GetProperty(name).GetString() ?? "";

    /// <summary>
    /// The full paths of the Compile items that MSBuild gave for a project as JSON.
    /// </summary>
    public static IEnumerable<string> CompileItems(JsonElement project) => Items(project, _compileItem);

    /// <summary>
    /// The full paths of the project's items of one type.
    /// </summary>
    private static IEnumerable<string> Items(JsonElement project, string type) =>
        ItemElements(project, type).Select(ItemPath);

    /// <summary>
    /// The text of a file on disk.
    /// </summary>
    private static SourceText ReadText(string path) => SourceText.From(File.ReadAllText(path));

    /// <summary>
    /// The full path of an item.
    /// </summary>
    private static string ItemPath(JsonElement item) => item.GetProperty(_fullPathMetadata).GetString()!;

    /// <summary>
    /// The text of one metadata of an item, empty when the item has no metadata of that name.
    /// </summary>
    private static string Metadata(JsonElement item, string name) =>
        item.TryGetProperty(name, out JsonElement value) ? value.GetString() ?? "" : "";

    /// <summary>
    /// The project's items of one type with their metadata, none when the JSON file lists none.
    /// </summary>
    private static IEnumerable<JsonElement> ItemElements(JsonElement project, string type) =>
        project.GetProperty("Items").TryGetProperty(type, out JsonElement items) ? items.EnumerateArray() : [];

    /// <summary>
    /// Loads the assemblies of the source generators from their paths.
    /// </summary>
    private sealed class AssemblyLoader : IAnalyzerAssemblyLoader {
        /// <inheritdoc/>
        public void AddDependencyLocation(string fullPath) {
        }

        /// <inheritdoc/>
        public Assembly LoadFromPath(string fullPath) => Assembly.LoadFrom(fullPath);
    }

    /// <summary>
    /// An AdditionalFiles item, read from disk when a generator asks for its text.
    /// </summary>
    /// <param name="path">The full path of the file.</param>
    private sealed class AdditionalFile(string path) : AdditionalText {
        /// <inheritdoc/>
        public override string Path => path;

        /// <inheritdoc/>
        public override SourceText GetText(CancellationToken cancellationToken = default) => ReadText(path);
    }

    /// <summary>
    /// The options the source generators read: every key of the generated editor config for the whole compilation,
    /// and the SourceItemGroup metadata of each AdditionalFiles item, which tells the Avalonia generator which files
    /// hold markup.
    /// </summary>
    /// <param name="config">The text of the editor config that MSBuild generated.</param>
    /// <param name="itemGroups">The SourceItemGroup of each AdditionalFiles item, by full path.</param>
    private sealed class OptionsProvider(string config, IReadOnlyDictionary<string, string> itemGroups)
        : AnalyzerConfigOptionsProvider {
        /// <inheritdoc/>
        public override AnalyzerConfigOptions GlobalOptions { get; } = new Options(config.Split('\n')
            .Where(line => !line.StartsWith('[') && line.IndexOf('=') > 0)
            .Select(line => line.Split('=', 2))
            .GroupBy(parts => parts[0].Trim())
            .ToDictionary(group => group.Key, group => group.Last()[1].Trim()));

        /// <inheritdoc/>
        public override AnalyzerConfigOptions GetOptions(SyntaxTree tree) => new Options([]);

        /// <inheritdoc/>
        public override AnalyzerConfigOptions GetOptions(AdditionalText textFile) => new Options(
            itemGroups.TryGetValue(textFile.Path, out string? group) && group.Length > 0
                ? new() { [$"build_metadata.{_additionalFilesItem}.{_sourceItemGroupMetadata}"] = group }
                : []);

        /// <summary>
        /// Options read from a dictionary.
        /// </summary>
        /// <param name="values">The options by key.</param>
        private sealed class Options(Dictionary<string, string> values) : AnalyzerConfigOptions {
            /// <inheritdoc/>
            public override bool TryGetValue(string key, [NotNullWhen(true)] out string? value) =>
                values.TryGetValue(key, out value);
        }
    }
}