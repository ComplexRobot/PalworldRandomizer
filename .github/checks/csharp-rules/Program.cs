global using Verdict = (string Location, bool Ok);
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

/// <summary>
/// The entry point of the C# rules tool, and its rules by name.
/// </summary>
internal static class Program {
    /// <summary>
    /// Usage: CSharpRules &lt;rule&gt; &lt;file list&gt; [projects folder] [publish folder], where the rule is
    /// blank-lines, doc-comments, layers, method-length, nesting, static-state, catch-types, type-cycles,
    /// one-type-per-file, single-letter-names, qualification, predefined-types, using-directives, operator-placement,
    /// unnecessary-suppressions, comments or names. Checks every .cs file named in the list, one path per line, with
    /// the rule named by the first argument. A syntax rule parses the files with DEBUG defined, as the Debug build
    /// compiles them. A compilation rule (layers, catch-types, type-cycles, qualification, predefined-types,
    /// unnecessary-suppressions) needs the projects folder that csharp_projects.sh wrote, and judges the files in the
    /// compilations of those projects. layers also reads the publish folder that the script wrote, and judges the
    /// markup files named in the list as well. unnecessary-suppressions also reads the compiler logs in the folder
    /// named by the environment variable COMPILER_LOGS. The syntax rules comments and names judge nothing. Each needs
    /// an output file in place of the projects folder, and appends the comments, or the declared names and string
    /// literals, of each file to it for the writing checks. Prints each failure as "file(line): ..." and exits 1 on any
    /// failure, on a syntax or compile error in a file and on a run that checks nothing. Exits 2 on an unknown rule or
    /// a missing argument.
    /// </summary>
    private static int Main(string[] args) {
        // The writer of the output file for the rules comments and names. Lazy reads the path from the arguments when
        // one of those rules checks its first file, and the check of the arguments below runs before that.
        Lazy<IRecordWriter> output = new(() => new RecordFile(args[2]));
        IReadOnlyDictionary<string, Rule> rules = Rules(output);
        string? wrongCall = WrongCall(args, rules);

        if (wrongCall != null) {
            WriteError(wrongCall);
            return 2;
        }

        var (what, problem, syntax, compiled) = rules[args[0]];
        string[] listed = [.. File.ReadAllLines(args[1]).Select(line => line.Trim())];
        string[] files = [.. listed.Where(line => line.EndsWith(".cs", StringComparison.Ordinal))];
        List<string> errors = [];
        List<Verdict> verdicts = [];
        string errorKind = "syntax errors";

        if (compiled == null) {
            CheckSyntax(files, syntax!, errors, verdicts);
        } else {
            var projects = Projects.Load(args[2], files, [.. listed.Where(Markup.IsMarkup)],
                args.ElementAtOrDefault(3));
            errorKind = "errors";
            errors.AddRange(projects.Problems);
            verdicts.AddRange(compiled(projects));
        }

        Console.WriteLine($"{verdicts.Count} {what} checked in {files.Length} C# files.");
        return Report(what, problem, errorKind, errors, verdicts);
    }

    /// <summary>
    /// The rules by name, where the rules comments and names append to the output file that
    /// <paramref name="output"/> writes.
    /// </summary>
    private static IReadOnlyDictionary<string, Rule> Rules(Lazy<IRecordWriter> output) =>
        new Dictionary<string, Rule> {
            ["blank-lines"] = new("statements that open a scoped block", "without an empty line before them",
                BlankLines.Check, null),
            ["doc-comments"] = new("types and members", "without a /// documentation comment", DocComments.Check,
                null),
            ["layers"] = new("projects, references, names, expressions and UI conditions",
                "that break the rules of their layer, or test folders whose code could ship with the app", null,
                Layers.Check),
            ["method-length"] = new("methods, constructors, accessors and local functions", "longer than 60 lines",
                MethodLength.Check, null),
            ["nesting"] = new("statements", "deeper than three levels", Nesting.Check, null),
            ["static-state"] = new("static and constant fields and static properties", "that can be assigned",
                StaticState.Check, null),
            ["catch-types"] = new("catch clauses", "without a type, of type System.Exception or with an empty block",
                null, CatchTypes.Check),
            ["type-cycles"] = new("types", "in a cycle of references", null, TypeCycles.Check),
            ["unnecessary-suppressions"] = new("source suppressions, compiler logs, projects and files",
                "that suppress nothing the compiler reported, or that the check cannot judge", null,
                UnnecessarySuppressions.Check),
            ["one-type-per-file"] = new("files", "with more than one top-level type", OneTypePerFile.Check, null),
            ["single-letter-names"] = new("declared names", "of a single letter outside the exemptions",
                SingleLetterNames.Check, null),
            ["qualification"] = new("qualification settings and accesses through this.",
                "that are missing or unsupported, or whose this. no local or parameter of the same name needs", null,
                Qualification.Check),
            ["predefined-types"] = new("predefined type settings and framework type names",
                "that are missing or unsupported, or that name a type where IDE0049 wants its C# keyword", null,
                PredefinedTypes.Check),
            ["using-directives"] = new("using settings and using directives",
                "that are missing or unsupported, or that follow an empty line or put System after another namespace",
                UsingDirectives.Check, null),
            ["operator-placement"] = new("operator placement settings and wrapped binary operators",
                "that are missing or unsupported, or that end a line above their right operand",
                OperatorPlacement.Check, null),
            [Comments.Rule] = new("comments", "left out of the output file",
                tree => Comments.Check(tree, output.Value), null),
            [Names.Rule] = new("declared names and string literals", "left out of the output file",
                tree => Names.Check(tree, output.Value), null),
        };

    /// <summary>
    /// The error of a call with no rule, an unknown rule, no file list or, for comments and names, no output file or,
    /// for a compilation rule, no projects folder, or null for a call that names all the tool needs.
    /// </summary>
    private static string? WrongCall(string[] args, IReadOnlyDictionary<string, Rule> rules) => args switch {
        [] => "Missing argument: the rule",
        [string name, ..] when !rules.ContainsKey(name) => $"Unknown rule {name}",
        [_] => "Missing argument: the file list",
        [Comments.Rule or Names.Rule, _] => $"Missing argument: the output file that {args[0]} writes",
        [string name, _] when rules[name].Compiled != null =>
            $"Missing argument: the projects folder that {name} needs",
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
    /// A rule of the tool: what it checks, the problem it fails, and its check of one syntax tree or of the
    /// compilations of the projects.
    /// </summary>
    /// <param name="What">What the rule checks, as its printed lines name it.</param>
    /// <param name="Problem">The problem that a checked item fails with, as its printed lines name it.</param>
    /// <param name="Syntax">The check of one syntax tree, or null for a compilation rule.</param>
    /// <param name="Compiled">The check of the compilations of the projects, or null for a syntax rule.</param>
    private sealed record Rule(string What, string Problem, Func<SyntaxTree, IEnumerable<Verdict>>? Syntax,
        Func<Projects, IEnumerable<Verdict>>? Compiled);
}