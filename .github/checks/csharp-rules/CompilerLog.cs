global using SuppressedResult =
    (string Id, string File, Microsoft.CodeAnalysis.Text.LinePositionSpan Span, string Type);
using System.Text.Json;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// One compile of a project as compiler_logs.props recorded it: the SARIF 2.1 log that the compiler wrote, and beside
/// it the list that MSBuild wrote after the compile, with the language version, the preprocessor symbols and the full
/// path of each compiled file. Both are named after the project and the configuration, followed in a publish with a
/// publish profile by a hyphen and the profile, as in PalworldRandomizer.Core.Debug.sarif,
/// PalworldRandomizer.Core.Debug.sources and PalworldRandomizer.Desktop.Release-Windows.sarif.
/// </summary>
/// <param name="name">The name of the project.</param>
/// <param name="configuration">The configuration, followed by a hyphen and the profile in a publish with one.</param>
/// <param name="options">The parse options of the compile.</param>
/// <param name="sources">The full paths of the files the compile compiled.</param>
/// <param name="results">Each result of the log that a pragma or a SuppressMessage attribute suppressed.</param>
internal sealed class CompilerLog(string name, string configuration, CSharpParseOptions options,
    IReadOnlyList<string> sources, IReadOnlyList<SuppressedResult> results) {
    /// <summary>
    /// The extension of a compiler's log.
    /// </summary>
    public const string LogExtension = ".sarif";

    /// <summary>
    /// The extension of the list of what a compile compiled.
    /// </summary>
    public const string ListExtension = ".sources";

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
    /// The SARIF version of the log.
    /// </summary>
    private const string _sarifVersion = "2.1.0";

    /// <summary>
    /// The unit that the columns of the log count.
    /// </summary>
    private const string _columnKind = "utf16CodeUnits";

    /// <summary>
    /// The kind of a suppression in the source.
    /// </summary>
    private const string _inSource = "inSource";

    /// <summary>
    /// The key of the list's line that holds the language version, empty when the project sets none.
    /// </summary>
    private const string _languageKey = "language";

    /// <summary>
    /// The key of each of the list's lines that holds a preprocessor symbol.
    /// </summary>
    private const string _symbolKey = "define";

    /// <summary>
    /// The key of each of the list's lines that holds the full path of a compiled file.
    /// </summary>
    private const string _compiledKey = "compile";

    /// <summary>
    /// The name of the project.
    /// </summary>
    public string Name { get; } = name;

    /// <summary>
    /// The project and the configuration it was built in, with the publish profile of a publish, as the failure lines
    /// name a build.
    /// </summary>
    public string Build { get; } = $"{name} in {configuration}";

    /// <summary>
    /// The language version and the preprocessor symbols of the compile.
    /// </summary>
    public CSharpParseOptions Options { get; } = options;

    /// <summary>
    /// The full paths of the files the compile compiled, generated files included.
    /// </summary>
    public IReadOnlyList<string> Sources { get; } = sources;

    /// <summary>
    /// Each result that a pragma or a SuppressMessage attribute suppressed: its ID, the full path of its file, its
    /// span counted from 0, and the suppression type the compiler wrote.
    /// </summary>
    public IReadOnlyList<SuppressedResult> Results { get; } = results;

    /// <summary>
    /// Reads the log at the path and the list beside it. Adds a problem for each way they fail, and returns null when
    /// it adds one: the list is missing, a file was written before <paramref name="started"/>, the log is no complete
    /// SARIF 2.1 log of one compiler run, a suppressed result lacks its place, its ID or its suppression type, or the
    /// list does not give one language version and at least one compiled file.
    /// </summary>
    public static CompilerLog? Read(string logPath, DateTime started, List<string> problems) {
        string listPath = Path.ChangeExtension(logPath, ListExtension);
        string build = Path.GetFileNameWithoutExtension(logPath);
        int separator = build.LastIndexOf('.');
        int before = problems.Count;

        if (!File.Exists(listPath)) {
            problems.Add($"{logPath}: no list of the compiled files beside it");
            return null;
        }

        problems.AddRange(new[] { logPath, listPath }
            .Where(path => File.GetLastWriteTimeUtc(path) < started)
            .Select(static path => $"{path}: written before the builds of this check started"));

        if (separator <= 0) {
            problems.Add($"{logPath}: not named after a project and a configuration");
        }

        IReadOnlyList<SuppressedResult> results = ReadResults(logPath, problems);
        var list = File.ReadAllLines(listPath)
            .Where(static line => line.Length > 0)
            .Select(static line => line.Split('=', 2))
            .ToLookup(static parts => parts[0], static parts => parts.Length > 1 ? parts[1] : "");
        problems.AddRange(ListProblems(listPath, list));
        return problems.Count > before
            ? null
            : new(build[..separator], build[(separator + 1)..], ParseOptions(list), [.. list[_compiledKey]], results);
    }

    /// <summary>
    /// The problems of the list: a key it does not know, a language version that it does not give once or that the
    /// compiler does not know, a compiled file that is no full path, and no compiled file.
    /// </summary>
    private static IEnumerable<string> ListProblems(string listPath, ILookup<string, string> list) {
        string[] keys = [_languageKey, _symbolKey, _compiledKey];
        string language = list[_languageKey].FirstOrDefault() ?? "";
        (bool Fails, string Problem)[] checks = [
            (list.Any(group => !keys.Contains(group.Key)), "holds a line with an unknown key"),
            (list[_languageKey].Count() != 1, $"does not give one {_languageKey} line"),
            (language.Length > 0 && !LanguageVersionFacts.TryParse(language, out _),
                $"gives the {_languageKey} {language}, which the compiler does not know"),
            (!list[_compiledKey].Any(), "names no compiled file"),
            (!list[_compiledKey].All(Path.IsPathFullyQualified), "names a compiled file without its full path"),
        ];
        return checks.Where(static check => check.Fails).Select(check => $"{listPath}: {check.Problem}");
    }

    /// <summary>
    /// The language version and the preprocessor symbols of the list, the compiler's default version when the list
    /// gives none.
    /// </summary>
    private static CSharpParseOptions ParseOptions(ILookup<string, string> list) => CSharpParseOptions.Default
        .WithLanguageVersion(LanguageVersionFacts.TryParse(list[_languageKey].Single(), out LanguageVersion version)
            ? version
            : LanguageVersion.Default)
        .WithPreprocessorSymbols(list[_symbolKey]);

    /// <summary>
    /// The suppressed results of the log at the path. Adds a problem when it is no JSON or lacks a part that a
    /// complete log has.
    /// </summary>
    private static IReadOnlyList<SuppressedResult> ReadResults(string logPath, List<string> problems) {
        try {
            using var document = JsonDocument.Parse(File.ReadAllText(logPath));
            return SuppressedResults(document.RootElement, logPath, problems);
        } catch (JsonException exception) {
            return Malformed(logPath, exception, problems);
        } catch (KeyNotFoundException exception) {
            return Malformed(logPath, exception, problems);
        } catch (InvalidOperationException exception) {
            return Malformed(logPath, exception, problems);
        } catch (FormatException exception) {
            return Malformed(logPath, exception, problems);
        }
    }

    /// <summary>
    /// Adds the problem of a log that is no JSON or lacks a part of a complete log, and returns no results.
    /// </summary>
    private static IReadOnlyList<SuppressedResult> Malformed(string logPath, Exception exception,
        List<string> problems) {
        problems.Add($"{logPath}: not a complete SARIF log: {exception.Message}");
        return [];
    }

    /// <summary>
    /// The suppressed results of the log's one run. Adds a problem when the log is of another SARIF version, holds
    /// other than one run, or counts its columns in another unit, and for each suppressed result that it cannot place.
    /// </summary>
    private static IReadOnlyList<SuppressedResult> SuppressedResults(JsonElement root, string logPath,
        List<string> problems) {
        JsonElement[] runs = [.. root.GetProperty("runs").EnumerateArray()];
        string version = root.GetProperty("version").GetString() ?? "";

        if (version != _sarifVersion || runs.Length != 1) {
            problems.Add($"{logPath}: SARIF {version} with {runs.Length} runs, not SARIF {_sarifVersion} with one");
            return [];
        }

        string columns = runs[0].GetProperty("columnKind").GetString() ?? "";
        string tool = runs[0].GetProperty("tool").GetProperty("driver").GetProperty("name").GetString() ?? "";

        if (columns != _columnKind || tool.Length == 0) {
            problems.Add($"{logPath}: columns in {columns} by the tool {tool}, not in {_columnKind} by a named tool");
        }

        return [
            .. runs[0].GetProperty("results").EnumerateArray()
                .Where(static result => result.TryGetProperty("suppressions", out JsonElement suppressions)
                    && suppressions.GetArrayLength() > 0)
                .SelectMany(result => Result(result, logPath, problems)),
        ];
    }

    /// <summary>
    /// The suppressed result as its ID, the full path of its file, its span counted from 0 and its suppression type,
    /// or none when a diagnostic suppressor suppressed it. Adds a problem, and gives none, when it has no single
    /// suppression in the source of a known type, no ID or no place in a file.
    /// </summary>
    private static IEnumerable<SuppressedResult> Result(JsonElement result, string logPath, List<string> problems) {
        string id = result.GetProperty("ruleId").GetString() ?? "";
        JsonElement[] suppressions = [.. result.GetProperty("suppressions").EnumerateArray()];
        string kind = suppressions[0].GetProperty("kind").GetString() ?? "";
        string type = suppressions[0].TryGetProperty("properties", out JsonElement properties)
            && properties.TryGetProperty("suppressionType", out JsonElement value)
                ? value.GetString() ?? ""
                : "";

        if (type.StartsWith(_suppressorType, StringComparison.Ordinal)) {
            return [];
        }

        if (id.Length == 0 || suppressions.Length != 1 || kind != _inSource
            || type is not (PragmaType or _attributeType)) {
            problems.Add($"{logPath}: the suppressed result {id} has {suppressions.Length} suppressions, the first of "
                + $"kind {kind} and type {type}, not one in the source by a pragma or an attribute");
            return [];
        }

        return result.TryGetProperty("locations", out JsonElement locations) && locations.GetArrayLength() > 0
            ? Placed(id, type, locations[0].GetProperty("physicalLocation"), logPath, problems)
            : Unplaced(logPath, id, problems);
    }

    /// <summary>
    /// The suppressed result with its file and span. Adds a problem, and gives none, when its file is no full path or
    /// its region does not count lines and columns from 1.
    /// </summary>
    private static IEnumerable<SuppressedResult> Placed(string id, string type, JsonElement location, string logPath,
        List<string> problems) {
        string uri = location.GetProperty("artifactLocation").GetProperty("uri").GetString() ?? "";
        JsonElement region = location.GetProperty("region");
        int[] numbers = [.. new[] { "startLine", "startColumn", "endLine", "endColumn" }
            .Select(name => region.GetProperty(name).GetInt32())];

        if (!Uri.TryCreate(uri, UriKind.Absolute, out Uri? file) || !file.IsFile
            || numbers.Any(static number => number < 1)) {
            problems.Add($"{logPath}: the suppressed result {id} lies at {uri} lines and columns "
                + $"{string.Join(", ", numbers)}, not in a file counted from 1");
            return [];
        }

        LinePositionSpan span = new(new LinePosition(numbers[0] - 1, numbers[1] - 1),
            new LinePosition(numbers[2] - 1, numbers[3] - 1));
        return [(id, file.LocalPath, span, type)];
    }

    /// <summary>
    /// Adds the problem of a suppressed result without a place in a file, and gives none.
    /// </summary>
    private static IEnumerable<SuppressedResult> Unplaced(string logPath, string id, List<string> problems) {
        problems.Add($"{logPath}: the suppressed result {id} has no place in a file");
        return [];
    }
}