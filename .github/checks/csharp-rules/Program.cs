global using Verdict = (string Location, bool Ok);
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

/// <summary>
/// The entry point of the C# rules tool, and its rules by name.
/// </summary>
internal static class Program {
    /// <summary>
    /// The first argument that asks for the folders a rule reads in place of naming a rule to run.
    /// </summary>
    private const string _foldersQuery = "folders";

    /// <summary>
    /// The folder of the projects that csharp_projects.sh describes, which every compilation rule reads.
    /// </summary>
    private const string _projectsFolder = "projects";

    /// <summary>
    /// The folder of the projects as the workflows publish them, which csharp_projects.sh writes for layers.
    /// </summary>
    private const string _publishFolder = "publish";

    /// <summary>
    /// The folder of the compiler logs and the descriptions of the compiles, which compiler_logs.sh writes for
    /// unnecessary-suppressions.
    /// </summary>
    private const string _logsFolder = "logs";

    /// <summary>
    /// Usage: CSharpRules &lt;rule&gt; &lt;file list&gt; [folders or output file], where the rule is one that
    /// <see cref="Rules"/> names, or CSharpRules folders &lt;rule&gt;, which prints the names of the folders that the
    /// rule reads after the file list, in their order on one line, and prints an empty line for a rule that reads
    /// none. Checks every .cs file named in the list, each path followed by a NUL character as git ls-files -z writes
    /// it, with the rule named by the first argument. A syntax rule parses the files with DEBUG defined, as the Debug
    /// build compiles them. A compilation rule reads the projects folder that csharp_projects.sh wrote, and judges the
    /// files in the compilations of those projects. layers also reads the publish folder that the script wrote.
    /// unnecessary-suppressions also reads the logs folder that compiler_logs.sh wrote. The syntax rules comments and
    /// names judge nothing. Each needs an output file in place of the folders, and appends the comments, or the
    /// declared names and string literals, of each file to it for the writing checks. Prints each failure as
    /// "file(line): ..." and exits 1 on any failure, on a syntax or compile error in a file and on a run that checks
    /// nothing. Exits 2 on an unknown rule or a missing argument.
    /// </summary>
    private static int Main(string[] args) {
        // The writer of the output file for the rules comments and names. Lazy reads the path from the arguments when
        // one of those rules checks its first file, and the check of the arguments below runs before that.
        Lazy<IRecordWriter> output = new(() => new RecordFile(args[2]));
        IReadOnlyDictionary<string, Rule> rules = Rules(output, args);
        string? wrongCall = WrongCall(args, rules);

        if (wrongCall != null) {
            WriteError(wrongCall);
            return 2;
        }

        if (args[0] == _foldersQuery) {
            Console.WriteLine(string.Join(' ', rules[args[1]].Folders));
            return 0;
        }

        var (what, problem, syntax, compiled, folders) = rules[args[0]];
        string[] listed = File.ReadAllText(args[1]).Split('\0', StringSplitOptions.RemoveEmptyEntries);
        string[] files = [.. listed.Where(line => line.EndsWith(".cs", StringComparison.Ordinal))];
        List<string> errors = [];
        List<Verdict> verdicts = [];
        string errorKind = "syntax errors";

        if (compiled == null) {
            CheckSyntax(files, syntax!, errors, verdicts);
        } else {
            var projects = Projects.Load(args[2], files, folders.Contains(_publishFolder) ? args[3] : null);
            errorKind = "errors";
            errors.AddRange(projects.Problems);
            verdicts.AddRange(compiled(projects));
        }

        Console.WriteLine($"{verdicts.Count} {what} checked in {files.Length} C# files.");
        return Report(what, problem, errorKind, errors, verdicts);
    }

    /// <summary>
    /// The rules by name, where the rules comments and names append to the output file that
    /// <paramref name="output"/> writes, and unnecessary-suppressions reads the logs folder of the arguments.
    /// </summary>
    private static IReadOnlyDictionary<string, Rule> Rules(Lazy<IRecordWriter> output, string[] args) {
        string[] projects = [_projectsFolder];
        return new Dictionary<string, Rule> {
            ["blank-lines"] = new("statements that open a scoped block", "without an empty line before them",
                BlankLines.Check, null, []),
            ["doc-comments"] = new("types and members", "without a /// documentation comment", DocComments.Check,
                null, []),
            ["layers"] = new("projects, references, names and expressions",
                "that break the rules of their layer, or test folders whose code could ship with the app", null,
                Layers.Check, [_projectsFolder, _publishFolder]),
            ["method-length"] = new("methods, constructors, accessors and local functions",
                "to split into methods of about 50 lines", MethodLength.Check, null, []),
            ["nesting"] = new("statements", "deeper than three levels", Nesting.Check, null, []),
            ["static-state"] = new("static and constant fields and static properties", "that can be assigned",
                StaticState.Check, null, []),
            ["unsafe-code"] = new("keywords", "that allow unsafe code", UnsafeCode.Check, null, []),
            ["catch-types"] = new("catch clauses", "without a type, of type System.Exception or with an empty block",
                null, CatchTypes.Check, projects),
            ["type-cycles"] = new("types", "in a cycle of references", null, TypeCycles.Check, projects),
            ["unnecessary-suppressions"] = new("source suppressions, compiles, projects and files",
                "that suppress nothing the compiler reported, or that the check cannot judge", null,
                compiled => UnnecessarySuppressions.Check(compiled, args[3]), [_projectsFolder, _logsFolder]),
            ["one-type-per-file"] = new("files",
                "with more than one top-level type, or with another name than their type or one outside PascalCase",
                OneTypePerFile.Check, null, []),
            ["single-letter-names"] = new("declared names", "of a single letter outside the exemptions",
                SingleLetterNames.Check, null, []),
            ["coalesce-shift-attribute-placement"] = new("wrapped ?? and >>> operators and operators in attributes",
                "at the end of a line or on a line of their own, above their right operand",
                CoalesceShiftAttributePlacement.Check, null, []),
            [Comments.Rule] = new("comments", "left out of the output file",
                tree => Comments.Check(tree, output.Value), null, []),
            [Names.Rule] = new("declared names and string literals", "left out of the output file",
                tree => Names.Check(tree, output.Value), null, []),
        };
    }

    /// <summary>
    /// The error of a call with no rule, an unknown rule, no file list or, for comments and names, no output file or,
    /// for a compilation rule, a folder too few, or null for a call that names all the tool needs.
    /// </summary>
    private static string? WrongCall(string[] args, IReadOnlyDictionary<string, Rule> rules) => args switch {
        [] or [_foldersQuery] => "Missing argument: the rule",
        [_foldersQuery, string name] when !rules.ContainsKey(name) => $"Unknown rule {name}",
        [_foldersQuery, _] => null,
        [string name, ..] when !rules.ContainsKey(name) => $"Unknown rule {name}",
        [_] => "Missing argument: the file list",
        [Comments.Rule or Names.Rule, _] => $"Missing argument: the output file that {args[0]} writes",
        [string name, ..] when args.Length < 2 + rules[name].Folders.Count =>
            $"Missing argument: the {rules[name].Folders[args.Length - 2]} folder that {name} needs",
        _ => null,
    };

    /// <summary>
    /// Parses each of the files with DEBUG defined, and adds its syntax errors to <paramref name="errors"/> and what
    /// <paramref name="check"/> yields for it to <paramref name="verdicts"/>.
    /// </summary>
    private static void CheckSyntax(string[] files, Func<SyntaxTree, IEnumerable<Verdict>> check, List<string> errors,
        List<Verdict> verdicts) {
        CSharpParseOptions options = CSharpParseOptions.Default.WithPreprocessorSymbols("DEBUG");

        foreach (string file in files) {
            SyntaxTree tree = CSharpSyntaxTree.ParseText(File.ReadAllText(file), options, file);
            errors.AddRange(Projects.Errors(tree.GetDiagnostics()));
            verdicts.AddRange(check(tree));
        }
    }

    /// <summary>
    /// Prints the errors, the lack of anything checked and the failures, each under an error annotation, or, when
    /// it has none of them, a line that says no failure was found. Returns 1 when it printed an annotation and 0
    /// otherwise.
    /// </summary>
    private static int Report(string what, string problem, string errorKind, List<string> errors,
        List<Verdict> verdicts) {
        List<string> failures = [.. verdicts.Where(verdict => !verdict.Ok).Select(verdict => verdict.Location)];
        string failing = $"{what} {problem}";
        int status = 0;

        if (errors.Count > 0) {
            WriteError($"{errors.Count} {errorKind}, so the check cannot be trusted");
            errors.ForEach(Console.WriteLine);
            status = 1;
        }

        if (verdicts.Count == 0) {
            WriteError($"No {what} checked");
            status = 1;
        }

        if (failures.Count > 0) {
            WriteError($"{failures.Count} {failing}");
            failures.ForEach(Console.WriteLine);
            status = 1;
        }

        if (status == 0) {
            Console.WriteLine($"No {failing}.");
        }

        return status;
    }

    /// <summary>
    /// Prints the message as an error annotation of GitHub Actions.
    /// </summary>
    private static void WriteError(string message) => Console.WriteLine($"::error::{message}");

    /// <summary>
    /// A rule of the tool: what it checks, the problem it fails, its check of one syntax tree or of the compilations of
    /// the projects, and the folders it reads after the file list.
    /// </summary>
    /// <param name="What">What the rule checks, as its printed lines name it.</param>
    /// <param name="Problem">The problem that a checked item fails with, as its printed lines name it.</param>
    /// <param name="Syntax">The check of one syntax tree, or null for a compilation rule.</param>
    /// <param name="Compiled">The check of the compilations of the projects, or null for a syntax rule.</param>
    /// <param name="Folders">The names of the folders the rule reads after the file list, in their order.</param>
    private sealed record Rule(string What, string Problem, Func<SyntaxTree, IEnumerable<Verdict>>? Syntax,
        Func<Projects, IEnumerable<Verdict>>? Compiled, IReadOnlyList<string> Folders);
}