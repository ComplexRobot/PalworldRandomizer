global using SuppressionKey = (string File, int Position, string Id);
using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The rule unnecessary-suppressions. Judges the source suppressions of the tracked C# files by what the compiler
/// reported in the builds that compiler_logs.sh ran. Its logs folder holds, for each compile, the compiler's SARIF 2.1
/// log and the description of the compile that <see cref="Compile"/> reads, the logs written after the file
/// <see cref="_startedFile"/> there. A compile fails when <see cref="Compile"/> cannot read it, and so does a log that
/// no description names, a project that csharp_projects.sh describes but no readable compile covers, a compile of
/// another project, and a tracked file that a compile of its project compiled although the project's description lacks
/// it, or the reverse. Each compile's tracked files are parsed again with its own language version and preprocessor
/// symbols and bound in the project's compilation. A suppression fails when no compile credits it with a result that
/// it suppressed; one that several compiles parse, of several projects or of one project in Debug, in Release and in a
/// publish, passes when one of them does. A suppressed result in a tracked file that the check credits to no
/// suppression fails, and so do the forms that <see cref="SourceSuppressions"/> cannot judge and a line that reads like
/// a suppression in code that no compile compiles. format_settings.py fails a tracked C# file whose
/// dotnet_remove_unnecessary_suppression_exclusions is not none, the one value the rule supports.
/// </summary>
internal static class UnnecessarySuppressions {
    /// <summary>
    /// The file in the logs folder that compiler_logs.sh wrote before its builds started.
    /// </summary>
    private const string _startedFile = "started";

    /// <summary>
    /// Yields a failure for each problem of a compile, each log that no description names and each compile of a
    /// project that csharp_projects.sh does not describe, and a verdict on each described project, each tracked file
    /// and each source suppression, and the failures of every form, result and skipped line that the check cannot
    /// judge. Yields one failure alone when the logs folder lacks the file <see cref="_startedFile"/>.
    /// </summary>
    public static IEnumerable<Verdict> Check(Projects projects, string folder) {
        string startedPath = Path.Combine(folder, _startedFile);

        if (!File.Exists(startedPath)) {
            return [($"{folder}: no file {_startedFile}, which compiler_logs.sh writes into its logs folder", false)];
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
        List<Compile> compiles = ReadCompiles(folder, File.GetLastWriteTimeUtc(startedPath), ledger);

        foreach (Compile compile in compiles.Where(known => names.Contains(known.Project))) {
            Judge(compile, byProject.GetValueOrDefault(compile.Project) ?? [], tracked, ledger);
        }

        Console.WriteLine($"{compiles.Count} readable compiles, {ledger.SuppressionCount} source suppressions, "
            + $"{ledger.CreditedCount} of them credited with a suppressed result.");
        return [
            .. ledger.Verdicts,
            .. names.Order(StringComparer.Ordinal).Select(name =>
                ($"{name}: no readable compile of the project", compiles.Any(compile => compile.Project == name))),
            .. compiles.Where(compile => !names.Contains(compile.Project)).Select(static compile =>
                ($"{compile.Name}: a compile of a project that csharp_projects.sh does not describe", false)),
            .. tracked.Values.Order(StringComparer.Ordinal).Select(file =>
                ($"{file}: compiled by no readable compile", ledger.IsCovered(file))),
            .. ledger.SuppressionVerdicts(),
            .. ledger.SkippedVerdicts(),
        ];
    }

    /// <summary>
    /// The compiles that the descriptions in the folder describe and that <see cref="Compile"/> can read. Adds a
    /// failure for each problem of a compile and for each log in the folder that no description names.
    /// </summary>
    private static List<Compile> ReadCompiles(string folder, DateTime started, Ledger ledger) {
        List<(string Path, JsonElement Description)> descriptions = [
            .. Directory.GetFiles(folder, $"*{Compile.DescriptionExtension}")
                .Order(StringComparer.Ordinal)
                .Select(static path => (path, JsonDocument.Parse(File.ReadAllText(path)).RootElement)),
        ];
        HashSet<string> named =
            [.. descriptions.Select(static description => Compile.LogPath(description.Description))];
        ledger.Fail(Directory.GetFiles(folder, $"*{Compile.LogExtension}")
            .Select(Path.GetFullPath)
            .Where(log => !named.Contains(log))
            .Select(static log => $"{log}: a compiler log that no description of a compile names"));
        return [.. descriptions.SelectMany(description =>
            Read(description.Path, description.Description, started, ledger))];
    }

    /// <summary>
    /// The compile that the description at the path describes, or none when <see cref="Compile"/> cannot read it, with
    /// a failure added for each of its problems.
    /// </summary>
    private static IEnumerable<Compile> Read(string path, JsonElement description, DateTime started, Ledger ledger) {
        try {
            return [Compile.Read(path, description, started)];
        } catch (UnreadableCompileException exception) {
            ledger.Fail(exception.Problems);
            return [];
        }
    }

    /// <summary>
    /// Records what one compile shows: the tracked files it compiled, set against the description of its project, the
    /// suppressions, unsupported forms and lines of those files as the compile parsed them, and the suppression that
    /// each result it suppressed in a tracked file is credited to.
    /// </summary>
    private static void Judge(Compile compile, IReadOnlyList<TrackedTree> files,
        IReadOnlyDictionary<string, string> tracked, Ledger ledger) {
        HashSet<string> compiled = [
            .. compile.Sources.Select(source => TrackedPath(tracked, source)).OfType<string>(),
        ];
        HashSet<string> described = [.. files.Select(static file => file.Tree.FilePath)];
        ledger.Fail(compiled.Except(described).Select(file =>
            $"{file}: compiled by {compile.Name}, but not in the description of that project"));
        ledger.Fail(described.Except(compiled).Select(file =>
            $"{file}: in the description of {compile.Project}, but not compiled by {compile.Name}"));
        ledger.Cover(compiled);
        List<TrackedTree> judged = [.. files.Where(file => compiled.Contains(file.Tree.FilePath))];

        if (judged.Count == 0) {
            return;
        }

        var trees = judged.ToDictionary(static file => file.Tree.FilePath,
            file => CSharpSyntaxTree.ParseText(file.Tree.GetText(), compile.Options, file.Tree.FilePath));
        CSharpCompilation compilation = ((CSharpCompilation)judged[0].Model.Compilation)
            .RemoveSyntaxTrees(judged.Select(static file => file.Tree))
            .AddSyntaxTrees(trees.Values);

        foreach (SyntaxTree tree in trees.Values) {
            Record(compilation.GetSemanticModel(tree), compile, ledger);
        }

        foreach (SuppressedResult result in compile.Results) {
            string? file = TrackedPath(tracked, result.File);

            if (file != null) {
                Credit(result, file, trees.GetValueOrDefault(file), compilation, compile, ledger);
            }
        }
    }

    /// <summary>
    /// Records the suppressions of the model's tree as one compile parsed it, with the compile among those that parsed
    /// each, the failures of the forms the check cannot judge, the compile among those that parsed the file, and the
    /// lines of code that the compile skipped but that read like a suppression.
    /// </summary>
    private static void Record(SemanticModel model, Compile compile, Ledger ledger) {
        string file = model.SyntaxTree.FilePath;

        foreach ((int position, string id, string text) in SourceSuppressions.Find(model)) {
            ledger.See((file, position, id), Lines.Line(model.SyntaxTree, new TextSpan(position, 0)), text,
                compile.Name);
        }

        ledger.Parse(file, SourceSuppressions.InactiveLines(model.SyntaxTree));
        ledger.Add(SourceSuppressions.Unsupported(model));
    }

    /// <summary>
    /// Credits the suppressed result in the tracked file to the pragma or the attribute that suppressed it, as its
    /// suppression type says. Adds a failure when the compile did not parse the file for the check, when the result's
    /// span lies outside the file, or when no suppression of the result's ID there suppressed it.
    /// </summary>
    private static void Credit(SuppressedResult result, string file, SyntaxTree? tree, Compilation compilation,
        Compile compile, Ledger ledger) {
        string place = $"{file}({result.Span.Start.Line + 1}): {compile.Name} reports {result.Id} suppressed by a "
            + result.Type;
        TextSpan? span = tree == null ? null : Span(tree.GetText(), result.Span);
        SuppressionPlace? owner = tree == null || span == null
            ? null
            : result.Type == Compile.PragmaType
                ? PragmaPlace(file, SourceSuppressions.PragmaOwner(tree, result.Id, span.Value.Start))
                : SourceSuppressions.AttributeOwner(compilation.GetSemanticModel(tree), span.Value, result.Id);

        if (owner is { } credited) {
            ledger.Credit((credited.File, credited.Position, result.Id));
        } else {
            ledger.Fail([$"{place}, but the check finds no suppression of the ID there that did"]);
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
    /// What the compiles show, gathered across all of them.
    /// </summary>
    private sealed class Ledger {
        /// <summary>
        /// The verdicts on the compiles, the descriptions, the unsupported forms and the results credited to no
        /// suppression.
        /// </summary>
        private readonly List<Verdict> _verdicts = [];

        /// <summary>
        /// Each suppression that a compile parsed, with its line, its text and the names of the compiles that parsed
        /// it.
        /// </summary>
        private readonly Dictionary<SuppressionKey, (int Line, string Text, List<string> Compiles)> _seen = [];

        /// <summary>
        /// The suppressions that a compile credits with a suppressed result.
        /// </summary>
        private readonly HashSet<SuppressionKey> _credited = [];

        /// <summary>
        /// The tracked files that a readable compile compiled.
        /// </summary>
        private readonly HashSet<string> _covered = [];

        /// <summary>
        /// The number of compiles that parsed each tracked file.
        /// </summary>
        private readonly Dictionary<string, int> _parses = [];

        /// <summary>
        /// For each line of a tracked file that reads like a suppression, the number of compiles that skipped it.
        /// </summary>
        private readonly Dictionary<(string File, int Line), int> _skipped = [];

        /// <summary>
        /// The verdicts added so far, each once.
        /// </summary>
        public IEnumerable<Verdict> Verdicts => _verdicts.Distinct();

        /// <summary>
        /// The number of suppressions that a compile parsed.
        /// </summary>
        public int SuppressionCount => _seen.Count;

        /// <summary>
        /// The number of suppressions that a compile parsed and a compile credits with a suppressed result.
        /// </summary>
        public int CreditedCount => _seen.Keys.Count(_credited.Contains);

        /// <summary>
        /// Adds a failure for each of the lines.
        /// </summary>
        public void Fail(IEnumerable<string> failures) =>
            _verdicts.AddRange(failures.Select(static failure => (failure, false)));

        /// <summary>
        /// Adds the verdicts.
        /// </summary>
        public void Add(IEnumerable<Verdict> verdicts) => _verdicts.AddRange(verdicts);

        /// <summary>
        /// Records that a readable compile compiled the tracked files.
        /// </summary>
        public void Cover(IEnumerable<string> files) => _covered.UnionWith(files);

        /// <summary>
        /// True when a readable compile compiled the tracked file.
        /// </summary>
        public bool IsCovered(string file) => _covered.Contains(file);

        /// <summary>
        /// Records that the compile named <paramref name="compile"/> parsed the suppression with the key, at the line
        /// and with the text given.
        /// </summary>
        public void See(SuppressionKey key, int line, string text, string compile) {
            _seen.TryAdd(key, (line, text, []));
            _seen[key].Compiles.Add(compile);
        }

        /// <summary>
        /// Records that one more compile parsed the tracked file and skipped its given lines that read like a
        /// suppression.
        /// </summary>
        public void Parse(string file, IEnumerable<int> skippedLines) {
            foreach (int line in skippedLines.Distinct()) {
                _skipped[(file, line)] = _skipped.GetValueOrDefault((file, line)) + 1;
            }

            _parses[file] = _parses.GetValueOrDefault(file) + 1;
        }

        /// <summary>
        /// Records that a compile credits the suppression with the key with a suppressed result.
        /// </summary>
        public void Credit(SuppressionKey key) => _credited.Add(key);

        /// <summary>
        /// A verdict on each suppression that a compile parsed, in the order of the files and the source: it passes
        /// when a compile credits it with a suppressed result, and fails naming the compiles that parsed it.
        /// </summary>
        public IEnumerable<Verdict> SuppressionVerdicts() => _seen
            .OrderBy(static entry => entry.Key.File, StringComparer.Ordinal)
            .ThenBy(static entry => entry.Key.Position)
            .Select(entry => (
                $"{entry.Key.File}({entry.Value.Line}): {entry.Value.Text} suppresses nothing that the compiler "
                    + $"reported in {string.Join(", ", entry.Value.Compiles.Distinct().Order(StringComparer.Ordinal))}",
                _credited.Contains(entry.Key)));

        /// <summary>
        /// A failure for each line of a tracked file that reads like a suppression and that every compile that parsed
        /// the file skipped.
        /// </summary>
        public IEnumerable<Verdict> SkippedVerdicts() => _skipped
            .Where(line => line.Value == _parses[line.Key.File])
            .Select(static line => ($"{line.Key.File}({line.Key.Line}): reads like a suppression in code that no "
                + "compile compiles, so the check cannot judge it", false));
    }
}