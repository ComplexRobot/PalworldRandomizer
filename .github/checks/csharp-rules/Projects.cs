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
/// the syntax rules do. A reference to the output of another of the projects is that project's compilation.
/// </summary>
/// <param name="compilations">The compilations, each after the compilations it references.</param>
/// <param name="trackedFiles">The paths of the file list.</param>
/// <param name="problems">What makes the compilations unfit to judge the files.</param>
internal sealed class Projects(IReadOnlyList<CSharpCompilation> compilations, IReadOnlySet<string> trackedFiles,
    IReadOnlyList<string> problems) : IProjects {
    /// <summary>
    /// The errors of the compilations and of the source generators, the tracked C# files that are not in exactly one
    /// project, the projects without a C# file and the references that are missing.
    /// </summary>
    public IReadOnlyList<string> Problems { get; } = problems;

    /// <summary>
    /// Reads the JSON files in the folder and compiles each project after the projects it references.
    /// </summary>
    public static Projects Load(string folder, IReadOnlyCollection<string> files) {
        var tracked = files.ToDictionary(Path.GetFullPath, file => file);
        List<string> problems = [];
        Dictionary<string, CSharpCompilation> byTarget = [];
        List<CSharpCompilation> compilations = [];

        foreach (ProjectDescription project in InReferenceOrder(ReadDescriptions(folder, problems))) {
            CSharpCompilation compilation =
                RunGenerators(project, Compile(project, tracked, byTarget, problems), problems);
            byTarget[project.TargetPath] = compilation;
            compilations.Add(compilation);
        }

        problems.AddRange(Errors(compilations.SelectMany(compilation => compilation.GetDiagnostics())));
        problems.AddRange(NotInOneProject(files, compilations));
        return new(compilations, files.ToHashSet(), problems);
    }

    /// <inheritdoc/>
    public IEnumerable<TrackedTree> TrackedTrees() => compilations
        .SelectMany(compilation => compilation.SyntaxTrees
            .Where(tree => trackedFiles.Contains(tree.FilePath))
            .Select(tree => (tree, compilation.GetSemanticModel(tree))));

    /// <summary>
    /// The projects that the JSON files in the folder describe. Adds a problem for a folder without JSON files and for
    /// each project without a C# file.
    /// </summary>
    private static List<ProjectDescription> ReadDescriptions(string folder, List<string> problems) {
        List<ProjectDescription> projects = Directory.Exists(folder)
            ? [.. Directory.GetFiles(folder, "*.json").Order(StringComparer.Ordinal)
                .Select(path => new ProjectDescription(JsonDocument.Parse(File.ReadAllText(path)).RootElement))]
            : [];

        if (projects.Count == 0) {
            problems.Add($"{folder}: no project file of csharp_projects.sh");
        }

        problems.AddRange(projects.Where(project => !project.Sources.Any())
            .Select(project => $"{project.Name}: a project without a C# file"));
        return projects;
    }

    /// <summary>
    /// The projects, each after the projects whose output it references.
    /// </summary>
    private static List<ProjectDescription> InReferenceOrder(List<ProjectDescription> projects) {
        List<ProjectDescription> pending = [.. projects];
        List<ProjectDescription> ordered = [];

        while (pending.Count > 0) {
            HashSet<string> waiting = [.. pending.Select(project => project.TargetPath)];
            int next = pending.FindIndex(project => !project.References
                .Any(reference => reference != project.TargetPath && waiting.Contains(reference)));
            ordered.Add(pending[next]);
            pending.RemoveAt(next);
        }

        return ordered;
    }

    /// <summary>
    /// The compilation of the project's C# files, before the source generators ran. Adds a problem for each reference
    /// that neither exists nor is a compiled project.
    /// </summary>
    private static CSharpCompilation Compile(ProjectDescription project, IReadOnlyDictionary<string, string> tracked,
        IReadOnlyDictionary<string, CSharpCompilation> byTarget, List<string> problems) {
        CSharpParseOptions options = project.ParseOptions;
        List<SyntaxTree> trees = [.. project.Sources.Select(path =>
            CSharpSyntaxTree.ParseText(ReadText(path), options, tracked.GetValueOrDefault(path, path)))];
        ILookup<bool, string> references =
            project.References.ToLookup(path => byTarget.ContainsKey(path) || File.Exists(path));
        problems.AddRange(references[false].Select(path => $"{project.Name}: the reference {path} is missing"));
        IEnumerable<MetadataReference> metadata = references[true]
            .Select(path => byTarget.TryGetValue(path, out CSharpCompilation? other)
                ? other.ToMetadataReference()
                : (MetadataReference)MetadataReference.CreateFromFile(path));
        return CSharpCompilation.Create(project.Name, trees, metadata, new CSharpCompilationOptions(
            project.IsLibrary ? OutputKind.DynamicallyLinkedLibrary : OutputKind.ConsoleApplication,
            allowUnsafe: project.AllowsUnsafeCode,
            nullableContextOptions: NullableContextOptions.Enable));
    }

    /// <summary>
    /// The compilation with the code that the project's source generators add, given its additional files and the
    /// editor config that MSBuild generated. Adds a problem for each error that a generator reports.
    /// </summary>
    private static CSharpCompilation RunGenerators(ProjectDescription project, CSharpCompilation compilation,
        List<string> problems) {
        AssemblyLoader loader = new();
        List<ISourceGenerator> generators = [.. project.Analyzers
            .SelectMany(path => new AnalyzerFileReference(path, loader).GetGenerators(LanguageNames.CSharp))];
        string config = project.GeneratedConfig;
        OptionsProvider provider = new(File.Exists(config) ? File.ReadAllText(config) : "");
        IEnumerable<AdditionalText> additionalFiles = project.AdditionalFiles.Select(path => new AdditionalFile(path));
        CSharpGeneratorDriver.Create(generators, additionalFiles, project.ParseOptions, provider)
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
    /// A line for each file of the list that is in no project or in more than one.
    /// </summary>
    private static IEnumerable<string> NotInOneProject(IEnumerable<string> files,
        IEnumerable<CSharpCompilation> compilations) {
        ILookup<string, string> projects = compilations
            .SelectMany(compilation => compilation.SyntaxTrees
                .Select(tree => (tree.FilePath, Project: compilation.AssemblyName ?? "")))
            .ToLookup(entry => entry.FilePath, entry => entry.Project);
        return files.Where(file => projects[file].Count() != 1)
            .Select(file => $"{file}: in {projects[file].Count()} projects, not in exactly one");
    }

    /// <summary>
    /// The text of a file on disk.
    /// </summary>
    private static SourceText ReadText(string path) => SourceText.From(File.ReadAllText(path));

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
    /// The options the source generators read: every key of the generated editor config for the whole compilation, and
    /// none for a single file.
    /// </summary>
    /// <param name="config">The text of the editor config that MSBuild generated.</param>
    private sealed class OptionsProvider(string config) : AnalyzerConfigOptionsProvider {
        /// <inheritdoc/>
        public override AnalyzerConfigOptions GlobalOptions { get; } = new Options(config.Split('\n')
            .Where(line => !line.StartsWith('[') && line.IndexOf('=') > 0)
            .Select(line => line.Split('=', 2))
            .GroupBy(parts => parts[0].Trim())
            .ToDictionary(group => group.Key, group => group.Last()[1].Trim()));

        /// <inheritdoc/>
        public override AnalyzerConfigOptions GetOptions(SyntaxTree tree) => new Options([]);

        /// <inheritdoc/>
        public override AnalyzerConfigOptions GetOptions(AdditionalText textFile) => new Options([]);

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