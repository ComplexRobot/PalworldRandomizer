global using SuppressionKey = (string File, int Position, string Id);
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The rule unnecessary-suppressions. Judges the source suppressions of the tracked C# files by what the compiler
/// reported in the builds that compiler_logs.sh ran. The folder named by the environment variable
/// <see cref="_logsVariable"/> holds, for each compile, the compiler's SARIF 2.1 log and the list of what it compiled,
/// both written after the file <see cref="_startedFile"/> there. A log fails when it is incomplete, older than that
/// file or not SARIF 2.1, and so does a project that csharp_projects.sh describes but no complete log covers, a log of
/// another project, and a tracked file that a compile of its project compiled although the project's description
/// lacks it, or the reverse. Each compile's tracked files are parsed again with its own language version and
/// preprocessor symbols and bound in the project's compilation. A suppression fails when no compile credits it with a
/// result that it suppressed; one that several compiles parse, of several projects or of one project in Debug, in
/// Release and in a publish, passes when one of them does. A suppressed result in a tracked file that the check
/// credits to no suppression fails, and so do the forms that <see cref="SourceSuppressions"/> cannot judge and a line
/// that reads like a suppression in code that no compile compiles. Each tracked file fails unless the .editorconfig
/// files set <see cref="_exclusionsKey"/> to none for it, the one value the rule supports.
/// </summary>
internal static class UnnecessarySuppressions {
    /// <summary>
    /// The environment variable that names the folder of the compiler logs.
    /// </summary>
    private const string _logsVariable = "COMPILER_LOGS";

    /// <summary>
    /// The file in the folder of the compiler logs that compiler_logs.sh wrote before its builds started.
    /// </summary>
    private const string _startedFile = "started";

    /// <summary>
    /// The .editorconfig setting that lists the IDs whose suppressions the rule leaves alone.
    /// </summary>
    private const string _exclusionsKey = "dotnet_remove_unnecessary_suppression_exclusions";

    /// <summary>
    /// The values of <see cref="_exclusionsKey"/> that the rule supports.
    /// </summary>
    private static readonly string[] _supportedExclusions = ["none"];

    /// <summary>
    /// Yields a verdict on each compiler log, each described project, each tracked file and its setting of
    /// <see cref="_exclusionsKey"/>, and each source suppression, and the failures of every form and result that the
    /// check cannot judge.
    /// </summary>
    public static IEnumerable<Verdict> Check(Projects projects) {
        string folder = Environment.GetEnvironmentVariable(_logsVariable) ?? "";
        string startedPath = Path.Combine(folder, _startedFile);

        if (folder.Length == 0 || !File.Exists(startedPath)) {
            return [($"{_logsVariable}: names no folder that holds the file {_startedFile}", false)];
        }

        List<TrackedTree> files = [.. projects.TrackedTrees()];
        var byProject = files
            .GroupBy(static file => file.Model.Compilation.AssemblyName ?? "")
            .ToDictionary(static group => group.Key, static group => group.ToList());
        HashSet<string> names = [
            .. projects.Descriptions.Select(static project => Path.GetFileNameWithoutExtension(project.Output)),
        ];
        var tracked = files.Select(static file => file.Tree.FilePath).Distinct()
            .ToDictionary(Path.GetFullPath, static file => file);
        Ledger ledger = new();
        List<CompilerLog> logs = ReadLogs(folder, File.GetLastWriteTimeUtc(startedPath), ledger);

        foreach (CompilerLog log in logs.Where(known => names.Contains(known.Name))) {
            Judge(log, byProject.GetValueOrDefault(log.Name) ?? [], tracked, ledger);
        }

        Console.WriteLine($"{logs.Count} complete compiler logs, {ledger.Seen.Count} source suppressions, "
            + $"{ledger.Seen.Keys.Count(ledger.Credited.Contains)} of them credited with a suppressed result.");
        return [
            .. ledger.Verdicts.Distinct(),
            .. names.Order(StringComparer.Ordinal).Select(name =>
                ($"{name}: no complete compiler log of a build of the project", logs.Any(log => log.Name == name))),
            .. logs.Where(log => !names.Contains(log.Name)).Select(static log =>
                ($"{log.Build}: a compiler log of a project that csharp_projects.sh does not describe", false)),
            .. tracked.Values.Order(StringComparer.Ordinal).Select(file =>
                ($"{file}: compiled by no build with a complete compiler log", ledger.Covered.Contains(file))),
            .. SuppressionVerdicts(ledger),
            .. ledger.Skipped.Where(line => line.Value == ledger.Parses[line.Key.File]).Select(static line =>
                ($"{line.Key.File}({line.Key.Line}): reads like a suppression in code that no build compiles, so the "
                    + "check cannot judge it", false)),
            .. tracked.Values.Order(StringComparer.Ordinal).Select(static file =>
                EditorConfigSettings.Judge(file, _exclusionsKey, _supportedExclusions)),
        ];
    }

    /// <summary>
    /// The complete and fresh compiler logs in the folder. Adds a failure for each problem of a log, and for each
    /// list of compiled files without a log beside it.
    /// </summary>
    private static List<CompilerLog> ReadLogs(string folder, DateTime started, Ledger ledger) {
        string[] logPaths = [
            .. Directory.GetFiles(folder, $"*{CompilerLog.LogExtension}").Order(StringComparer.Ordinal),
        ];
        List<CompilerLog> logs = [];
        ledger.Verdicts.AddRange(Directory.GetFiles(folder, $"*{CompilerLog.ListExtension}")
            .Where(static list => !File.Exists(Path.ChangeExtension(list, CompilerLog.LogExtension)))
            .Select(static list => ($"{list}: a list of compiled files without the compiler's log beside it", false)));

        foreach (string path in logPaths) {
            List<string> problems = [];
            var log = CompilerLog.Read(path, started, problems);
            ledger.Verdicts.AddRange(problems.Select(static problem => (problem, false)));

            if (log != null) {
                logs.Add(log);
            }
        }

        return logs;
    }

    /// <summary>
    /// Records what one compile shows: the tracked files it compiled, set against the description of its project, the
    /// suppressions, unsupported forms and lines of those files as the compile parsed them, and the suppression that
    /// each result it suppressed in a tracked file is credited to.
    /// </summary>
    private static void Judge(CompilerLog log, IReadOnlyList<TrackedTree> files,
        IReadOnlyDictionary<string, string> tracked, Ledger ledger) {
        HashSet<string> compiled = [.. log.Sources.Select(source => TrackedPath(tracked, source)).OfType<string>()];
        HashSet<string> described = [.. files.Select(static file => file.Tree.FilePath)];
        ledger.Verdicts.AddRange(compiled.Except(described).Select(file =>
            ($"{file}: compiled by {log.Build}, but not in the description of that project", false)));
        ledger.Verdicts.AddRange(described.Except(compiled).Select(file =>
            ($"{file}: in the description of {log.Name}, but not compiled by {log.Build}", false)));
        ledger.Covered.UnionWith(compiled);
        List<TrackedTree> judged = [.. files.Where(file => compiled.Contains(file.Tree.FilePath))];

        if (judged.Count == 0) {
            return;
        }

        var trees = judged.ToDictionary(static file => file.Tree.FilePath,
            file => CSharpSyntaxTree.ParseText(file.Tree.GetText(), log.Options, file.Tree.FilePath));
        CSharpCompilation compilation = ((CSharpCompilation)judged[0].Model.Compilation)
            .RemoveSyntaxTrees(judged.Select(static file => file.Tree))
            .AddSyntaxTrees(trees.Values);

        foreach (SyntaxTree tree in trees.Values) {
            Record(compilation.GetSemanticModel(tree), log, ledger);
        }

        foreach (SuppressedResult result in log.Results) {
            string? file = TrackedPath(tracked, result.File);

            if (file != null) {
                Credit(result, file, trees.GetValueOrDefault(file), compilation, log, ledger);
            }
        }
    }

    /// <summary>
    /// Records the suppressions of the model's tree as one compile parsed it, with the compile among those that parsed
    /// each, the failures of the forms the check cannot judge, the compile among those that parsed the file, and the
    /// lines of code that the compile skipped but that read like a suppression.
    /// </summary>
    private static void Record(SemanticModel model, CompilerLog log, Ledger ledger) {
        string file = model.SyntaxTree.FilePath;

        foreach ((int position, string id, string text) in SourceSuppressions.Find(model)) {
            SuppressionKey key = (file, position, id);
            ledger.Seen.TryAdd(key, (Lines.Line(model.SyntaxTree, new TextSpan(position, 0)), text, []));
            ledger.Seen[key].Builds.Add(log.Build);
        }

        foreach (int line in SourceSuppressions.InactiveLines(model.SyntaxTree).Distinct()) {
            ledger.Skipped[(file, line)] = ledger.Skipped.GetValueOrDefault((file, line)) + 1;
        }

        ledger.Parses[file] = ledger.Parses.GetValueOrDefault(file) + 1;
        ledger.Verdicts.AddRange(SourceSuppressions.Unsupported(model));
    }

    /// <summary>
    /// Credits the suppressed result in the tracked file to the pragma or the attribute that suppressed it, as its
    /// suppression type says. Adds a failure when the compile did not parse the file for the check, when the result's
    /// span lies outside the file, or when no suppression of the result's ID there suppressed it.
    /// </summary>
    private static void Credit(SuppressedResult result, string file, SyntaxTree? tree, Compilation compilation,
        CompilerLog log, Ledger ledger) {
        string place = $"{file}({result.Span.Start.Line + 1}): {log.Build} reports {result.Id} suppressed by a "
            + result.Type;
        TextSpan? span = tree == null ? null : Span(tree.GetText(), result.Span);
        SuppressionPlace? owner = tree == null || span == null
            ? null
            : result.Type == CompilerLog.PragmaType
                ? PragmaPlace(file, SourceSuppressions.PragmaOwner(tree, result.Id, span.Value.Start))
                : SourceSuppressions.AttributeOwner(compilation.GetSemanticModel(tree), span.Value, result.Id);

        if (owner is { } credited) {
            ledger.Credited.Add((credited.File, credited.Position, result.Id));
        } else {
            ledger.Verdicts.Add(($"{place}, but the check finds no suppression of the ID there that did", false));
        }
    }

    /// <summary>
    /// The place of the pragma's ID at the position in the file, or null when no pragma suppressed the result.
    /// </summary>
    private static SuppressionPlace? PragmaPlace(string file, int? position) =>
        position is { } start ? (file, start) : null;

    /// <summary>
    /// The span of the text that the line and column span covers, or null when it lies outside the text.
    /// </summary>
    private static TextSpan? Span(SourceText text, LinePositionSpan span) =>
        span.End.Line < text.Lines.Count
        && span.Start.Character <= text.Lines[span.Start.Line].SpanIncludingLineBreak.Length
        && span.End.Character <= text.Lines[span.End.Line].SpanIncludingLineBreak.Length
            ? text.Lines.GetTextSpan(span)
            : null;

    /// <summary>
    /// The path in the file list of a file that the compile named by its full path, or null when the file is not
    /// tracked.
    /// </summary>
    private static string? TrackedPath(IReadOnlyDictionary<string, string> tracked, string path) =>
        tracked.GetValueOrDefault(Path.GetFullPath(path));

    /// <summary>
    /// A verdict on each suppression that a compile parsed, in the order of the files and the source: it passes when a
    /// compile credits it with a suppressed result, and fails naming the compiles that parsed it.
    /// </summary>
    private static IEnumerable<Verdict> SuppressionVerdicts(Ledger ledger) => ledger.Seen
        .OrderBy(static entry => entry.Key.File, StringComparer.Ordinal)
        .ThenBy(static entry => entry.Key.Position)
        .Select(entry => (
            $"{entry.Key.File}({entry.Value.Line}): {entry.Value.Text} suppresses nothing that the compiler reported "
                + $"in {string.Join(", ", entry.Value.Builds.Distinct().Order(StringComparer.Ordinal))}",
            ledger.Credited.Contains(entry.Key)));

    /// <summary>
    /// What the compiles show, gathered across all of them.
    /// </summary>
    private sealed class Ledger {
        /// <summary>
        /// The verdicts on the logs, the descriptions, the unsupported forms and the results credited to no
        /// suppression.
        /// </summary>
        public List<Verdict> Verdicts { get; } = [];

        /// <summary>
        /// Each suppression that a compile parsed, with its line, its text and the compiles that parsed it.
        /// </summary>
        public Dictionary<SuppressionKey, (int Line, string Text, List<string> Builds)> Seen { get; } = [];

        /// <summary>
        /// The suppressions that a compile credits with a suppressed result.
        /// </summary>
        public HashSet<SuppressionKey> Credited { get; } = [];

        /// <summary>
        /// The tracked files that a compile with a complete log compiled.
        /// </summary>
        public HashSet<string> Covered { get; } = [];

        /// <summary>
        /// The number of compiles that parsed each tracked file.
        /// </summary>
        public Dictionary<string, int> Parses { get; } = [];

        /// <summary>
        /// For each line of a tracked file that reads like a suppression, the number of compiles that skipped it.
        /// </summary>
        public Dictionary<(string File, int Line), int> Skipped { get; } = [];
    }
}