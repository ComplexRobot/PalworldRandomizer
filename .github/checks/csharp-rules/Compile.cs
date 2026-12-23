global using SuppressedResult =
    (string Id, string File, Microsoft.CodeAnalysis.Text.LinePositionSpan Span, string Type);
using System.Text.Json;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Sarif;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// One compile of a project in the builds that compiler_logs.sh ran, read from its description and its log. The
/// description is the JSON that MSBuild gave for the project with compiler_logs.props imported: the assembly name, the
/// build, the path of the log, the language version, the preprocessor symbols and the Compile items. The log is the
/// SARIF 2.1 log that the compiler wrote, read with the SARIF SDK.
/// </summary>
/// <param name="project">The assembly name of the project.</param>
/// <param name="name">The assembly name and the build, as the failure lines name the compile.</param>
/// <param name="options">The parse options of the compile.</param>
/// <param name="sources">The full paths of the files the compile compiled.</param>
/// <param name="results">Each result of the log that a pragma or a SuppressMessage attribute suppressed.</param>
internal sealed class Compile(string project, string name, CSharpParseOptions options,
    IReadOnlyList<string> sources, IReadOnlyList<SuppressedResult> results) {
    /// <summary>
    /// The extension of the description of a compile.
    /// </summary>
    public const string DescriptionExtension = ".json";

    /// <summary>
    /// The extension of a compiler's log.
    /// </summary>
    public const string LogExtension = ".sarif";

    /// <summary>
    /// The suppression type that the compiler writes for a result that a pragma suppressed.
    /// </summary>
    public const string PragmaType = "Pragma Directive";

    /// <summary>
    /// The suppression type that the compiler writes for a result that a SuppressMessage attribute suppressed.
    /// </summary>
    private const string _attributeType = "SuppressMessageAttribute";

    /// <summary>
    /// The start of the suppression type that the compiler writes for a result that a diagnostic suppressor in an
    /// analyzer package suppressed, which is no suppression in the source.
    /// </summary>
    private const string _suppressorType = "DiagnosticSuppressor";

    /// <summary>
    /// The property of a suppression in the log that holds its suppression type.
    /// </summary>
    private const string _typeProperty = "suppressionType";

    /// <summary>
    /// The property of the description that holds the assembly name.
    /// </summary>
    private const string _assemblyProperty = "AssemblyName";

    /// <summary>
    /// The property of the description that holds the build: the configuration, followed in a publish with a publish
    /// profile by a hyphen and the profile.
    /// </summary>
    private const string _buildProperty = "CompilerLogBuild";

    /// <summary>
    /// The property of the description that holds the path of the log.
    /// </summary>
    private const string _logProperty = "CompilerLogFile";

    /// <summary>
    /// The assembly name of the project.
    /// </summary>
    public string Project { get; } = project;

    /// <summary>
    /// The assembly name and the build, as in "PalworldRandomizer.Core in Debug" and
    /// "PalworldRandomizer.AppProcess in Release-Windows", as the failure lines name the compile.
    /// </summary>
    public string Name { get; } = name;

    /// <summary>
    /// The language version and the preprocessor symbols of the compile.
    /// </summary>
    public CSharpParseOptions Options { get; } = options;

    /// <summary>
    /// The full paths of the files that the project's Compile items name.
    /// </summary>
    public IReadOnlyList<string> Sources { get; } = sources;

    /// <summary>
    /// Each result that a pragma or a SuppressMessage attribute suppressed: its ID, the full path of its file, its
    /// span counted from 0, and the suppression type the compiler wrote.
    /// </summary>
    public IReadOnlyList<SuppressedResult> Results { get; } = results;

    /// <summary>
    /// The full path of the log of the compile that the description describes.
    /// </summary>
    public static string LogPath(JsonElement description) =>
        Path.GetFullPath(Projects.Property(description, _logProperty));

    /// <summary>
    /// Reads the compile that the description at the path describes, and its log. Throws
    /// <see cref="UnreadableCompileException"/> with each problem when the log is missing, the SARIF SDK cannot read
    /// it, it was written before <paramref name="started"/>, it is of another SARIF version than 2.1.0, it counts its
    /// columns in another unit than UTF-16 code units, or it holds a suppressed result whose suppression type is none
    /// of a pragma, a SuppressMessage attribute and a diagnostic suppressor.
    /// </summary>
    public static Compile Read(string descriptionPath, JsonElement description, DateTime started) {
        string logPath = LogPath(description);

        if (!File.Exists(logPath)) {
            throw new UnreadableCompileException([$"{descriptionPath}: no compiler log at {logPath}"]);
        }

        var log = Load(logPath);
        List<(Result Result, string Type)> suppressed = [
            .. log.Runs
                .SelectMany(static run => run.Results)
                .Where(static result => result.Suppressions is { Count: > 0 })
                .Select(static result => (Result: result, Type: SuppressionType(result.Suppressions[0])))
                .Where(static found => !found.Type.StartsWith(_suppressorType, StringComparison.Ordinal)),
        ];
        (bool Fails, string Problem)[] checks = [
            (File.GetLastWriteTimeUtc(logPath) < started, "written before the builds of this check started"),
            (log.Version != SarifVersion.Current, $"SARIF {log.Version}, not SARIF 2.1.0"),
            (log.Runs.Any(static run => run.ColumnKind != ColumnKind.Utf16CodeUnits),
                "columns counted in another unit than UTF-16 code units"),
            .. suppressed.Where(static found => found.Type is not (PragmaType or _attributeType))
                .Select(static found => (true, $"the suppressed result {found.Result.RuleId} has the suppression "
                    + $"type {found.Type}, not a pragma or a SuppressMessage attribute")),
        ];
        List<string> problems =
            [.. checks.Where(static check => check.Fails).Select(check => $"{logPath}: {check.Problem}")];

        if (problems.Count > 0) {
            throw new UnreadableCompileException(problems);
        }

        string project = Projects.Property(description, _assemblyProperty);
        return new(project, $"{project} in {Projects.Property(description, _buildProperty)}",
            Projects.ParseOptions(description), [.. Projects.CompileItems(description)],
            [.. suppressed.Select(static found => Placed(found.Result, found.Type))]);
    }

    /// <summary>
    /// The log at the path, read with the SARIF SDK. Throws <see cref="UnreadableCompileException"/> when the SDK
    /// cannot read it.
    /// </summary>
    private static SarifLog Load(string logPath) {
        try {
            return SarifLog.Load(logPath);
        } catch (Newtonsoft.Json.JsonException exception) {
            throw new UnreadableCompileException([$"{logPath}: no SARIF log that the SARIF SDK reads: "
                + exception.Message]);
        }
    }

    /// <summary>
    /// The suppression type that the compiler wrote for the suppression, empty when it wrote none.
    /// </summary>
    private static string SuppressionType(Suppression suppression) =>
        suppression.TryGetProperty(_typeProperty, out string type) ? type : "";

    /// <summary>
    /// The suppressed result as its ID, the full path of its file, its span counted from 0 and its suppression type.
    /// </summary>
    private static SuppressedResult Placed(Result result, string type) {
        PhysicalLocation location = result.Locations[0].PhysicalLocation;
        Region region = location.Region;
        LinePositionSpan span = new(new LinePosition(region.StartLine - 1, region.StartColumn - 1),
            new LinePosition(region.EndLine - 1, region.EndColumn - 1));
        return (result.RuleId, location.ArtifactLocation.Uri.LocalPath, span, type);
    }
}