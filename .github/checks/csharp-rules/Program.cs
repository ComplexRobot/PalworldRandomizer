global using Verdict = (string Location, bool Ok);
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

/// <summary>
/// The entry point of the C# rules tool, and its rules by name.
/// </summary>
internal static class Program {
    /// <summary>
    /// The rules by name, each with what it checks, the problem it fails, and its check of one syntax tree or of the
    /// compilations of the projects.
    /// </summary>
    private static readonly IReadOnlyDictionary<string, (string What, string Problem,
        Func<SyntaxTree, IEnumerable<Verdict>>? Syntax, Func<Projects, IEnumerable<Verdict>>? Compiled)> _rules =
        new Dictionary<string, (string What, string Problem, Func<SyntaxTree, IEnumerable<Verdict>>? Syntax,
            Func<Projects, IEnumerable<Verdict>>? Compiled)> {
            ["blank-lines"] = ("statements that open a scoped block", "without an empty line before them",
                BlankLines.Check, null),
            ["doc-comments"] = ("types and members", "without a /// documentation comment", DocComments.Check, null),
            ["layers"] = ("projects, references, names, expressions and UI conditions",
                "that break the rules of their layer, or test folders whose code could ship with the app", null,
                Layers.Check),
            ["method-length"] = ("methods, constructors, accessors and local functions", "longer than 60 lines",
                MethodLength.Check, null),
            ["nesting"] = ("statements", "deeper than three levels", Nesting.Check, null),
            ["static-state"] = ("static and constant fields and static properties", "that can be assigned",
                StaticState.Check, null),
            ["catch-types"] = ("catch clauses", "without a type, of type System.Exception or with an empty block",
                null, CatchTypes.Check),
            ["type-cycles"] = ("types", "in a cycle of references", null, TypeCycles.Check),
            ["one-type-per-file"] = ("files", "with more than one top-level type", OneTypePerFile.Check, null),
            ["single-letter-names"] = ("declared names", "of a single letter outside the exemptions",
                SingleLetterNames.Check, null),
            ["qualification"] = ("qualification settings and accesses through this.",
                "that are missing or unsupported, or whose this. no local or parameter of the same name needs", null,
                Qualification.Check),
            ["using-directives"] = ("using settings and using directives",
                "that are missing or unsupported, or that follow an empty line or put System after another namespace",
                UsingDirectives.Check, null),
            ["operator-placement"] = ("operator placement settings and wrapped binary operators",
                "that are missing or unsupported, or that end a line above their right operand",
                OperatorPlacement.Check, null),
        };

    /// <summary>
    /// Usage: CSharpRules &lt;rule&gt; &lt;file list&gt; [projects folder] [publish folder], where the rule is
    /// blank-lines, doc-comments, layers, method-length, nesting, static-state, catch-types, type-cycles,
    /// one-type-per-file, single-letter-names, qualification, using-directives or operator-placement. Checks every .cs
    /// file named in the list, one path per line, with the rule named by the first argument. A syntax rule parses the
    /// files with DEBUG defined, as the Debug build compiles them. A compilation rule (layers, catch-types,
    /// type-cycles, qualification) needs the projects folder that csharp_projects.sh
    /// wrote, and judges the files in the compilations of those projects. layers also reads the publish folder that
    /// the script wrote, and judges the markup files named in the list as well. Prints each failure as
    /// "file(line): ..." and exits 1 when there is one, when a file has a syntax or compile error or when nothing was
    /// checked. Exits 2 on an unknown rule or a missing argument.
    /// </summary>
    private static int Main(string[] args) {
        string? wrongCall = WrongCall(args);

        if (wrongCall != null) {
            WriteError(wrongCall);
            return 2;
        }

        var (what, problem, syntax, compiled) = _rules[args[0]];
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
    /// The error of a call with no rule, an unknown rule, no file list or, for a compilation rule, no projects folder,
    /// or null for a call that names all the tool needs.
    /// </summary>
    private static string? WrongCall(string[] args) => args switch {
        [] => "Missing argument: the rule",
        [string name, ..] when !_rules.ContainsKey(name) => $"Unknown rule {name}",
        [_] => "Missing argument: the file list",
        [string name, _] when _rules[name].Compiled != null =>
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
    /// there is none of them, a line that says no failure was found. Returns 1 when it printed an annotation and 0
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
}