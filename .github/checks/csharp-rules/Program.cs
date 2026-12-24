global using Verdict = (string Location, bool Ok);
using System.Text.RegularExpressions;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

/// <summary>
/// The entry point of the C# rules tool, and its rules by name.
/// </summary>
internal static class Program {
    /// <summary>
    /// The first argument that runs each rule that judges the files, in place of the name of one rule.
    /// </summary>
    private const string _everyRule = "all";

    /// <summary>
    /// The number of arguments that the tool takes.
    /// </summary>
    private const int _argumentCount = 3;

    /// <summary>
    /// The file of the patterns that the rule abbreviations looks for, from the top of the repo.
    /// </summary>
    private const string _abbreviationsFile = ".github/checks/Abbreviations.txt";

    /// <summary>
    /// Usage: CSharpRules &lt;all or a rule&gt; &lt;file list&gt; &lt;projects folder or output file&gt;. Checks
    /// every .cs file named in the list, each path followed by a NUL character as git ls-files -z writes it, with the
    /// rule that the first argument names or with each of <see cref="Rules"/>, whatever the rules before it found. A
    /// syntax rule parses the files with DEBUG defined, as the Debug build compiles them. A compilation rule judges the
    /// files in the compilations of the projects that csharp_projects.sh described in the projects folder. The rule
    /// comments judges nothing and runs only by its name. It takes an output file in place of the folder, and appends
    /// the comments of each file to it for the writing checks.
    /// Prints each failure as "file(line): ..." under an error annotation of its rule. Exits 1 on any failure, on a
    /// rule that checks nothing and on a syntax or compile error in a file, and 2 on an unknown rule or another number
    /// of arguments.
    /// </summary>
    private static int Main(string[] args) {
        List<Rule> rules = args.Length == _argumentCount ? Named(args[0], new RecordFile(args[2])) : [];

        if (rules.Count == 0) {
            WriteError("Usage", $"CSharpRules <{_everyRule} or a rule> <file list> <projects folder or output file>");
            return 2;
        }

        string[] files = [.. File.ReadAllText(args[1]).Split('\0')
            .Where(path => path.EndsWith(".cs", StringComparison.Ordinal))];
        List<SyntaxTree> trees = [.. files.Select(Parse)];
        Lazy<IProjects> projects = new(() => Projects.Load(args[2], files));
        Console.WriteLine($"{files.Length} C# files.");
        int failed = rules.Count(rule => !Passes(rule, [.. rule.Check(trees, projects)]));
        List<string> errors = [.. trees.SelectMany(tree => Projects.Errors(tree.GetDiagnostics()))
            .Concat(projects.IsValueCreated ? projects.Value.Problems : [])
            .Distinct()];

        if (errors.Count > 0) {
            WriteError("C# rules", $"{errors.Count} errors in the files or projects, so no rule can be trusted");
            errors.ForEach(Console.WriteLine);
        }

        return failed + errors.Count > 0 ? 1 : 0;
    }

    /// <summary>
    /// The rules that judge the files for <see cref="_everyRule"/>, and otherwise the rule of that name, or none.
    /// </summary>
    private static List<Rule> Named(string name, IRecordWriter output) {
        List<Rule> rules = Rules();
        return name == _everyRule
            ? rules
            : [.. rules.Concat(Recorders(output)).Where(rule => rule.Name == name)];
    }

    /// <summary>
    /// The rules that judge nothing and append what they read of each file to the output.
    /// </summary>
    private static List<Rule> Recorders(IRecordWriter output) => [
        new(Comments.Rule, "comments", "left out of the output file", tree => Comments.Check(tree, output)),
    ];

    /// <summary>
    /// The rules that judge the files.
    /// </summary>
    private static List<Rule> Rules() {
        Lazy<Regex> abbreviation = new(() => Abbreviations.Pattern(File.ReadLines(_abbreviationsFile)));
        return [
            new("blank-lines", "statements that open a scoped block", "without an empty line before them",
                BlankLines.Check),
            new("doc-comments", "types and members", "without a /// documentation comment", DocComments.Check),
            new("method-length", "methods, constructors, accessors and local functions",
                "to split into methods of about 50 lines", MethodLength.Check),
            new("nesting", "statements", "deeper than three levels", Nesting.Check),
            new("static-state", "static and constant fields and static properties", "that can be assigned",
                StaticState.Check),
            new("unsafe-code", "keywords", "that allow unsafe code", UnsafeCode.Check),
            new("suppressions", "attributes and #pragma warning directives", "that suppress a diagnostic",
                Suppressions.Check),
            new("one-type-per-file", "files",
                "with more than one top-level type, or with another name than their type or one outside PascalCase",
                OneTypePerFile.Check),
            new("single-letter-names", "declared names", "of a single letter outside the exemptions",
                SingleLetterNames.Check),
            new("abbreviations", "declared names", "with an abbreviation that breaks the names rule",
                tree => Abbreviations.Check(tree, abbreviation.Value)),
            new("coalesce-shift-attribute-placement", "wrapped ?? and >>> operators and operators in attributes",
                "at the end of a line or on a line of their own, above their right operand",
                CoalesceShiftAttributePlacement.Check),
            new("catch-types", "catch clauses", "without a type, of type System.Exception or with an empty block",
                (_, projects) => CatchTypes.Check(projects.Value)),
            new("type-cycles", "types", "in a cycle of references",
                (_, projects) => TypeCycles.Check(projects.Value)),
        ];
    }

    /// <summary>
    /// The syntax tree of the file, parsed with DEBUG defined.
    /// </summary>
    private static SyntaxTree Parse(string file) => CSharpSyntaxTree.ParseText(File.ReadAllText(file),
        CSharpParseOptions.Default.WithPreprocessorSymbols("DEBUG"), file);

    /// <summary>
    /// Prints how many items the rule checked and how many failed. Prints the failures under an error annotation, and
    /// another annotation when the rule checked nothing. Returns whether it printed no annotation.
    /// </summary>
    private static bool Passes(Rule rule, List<Verdict> verdicts) {
        List<string> failures = [.. verdicts.Where(verdict => !verdict.Ok).Select(verdict => verdict.Location)];
        Console.WriteLine($"{rule.Name}: {verdicts.Count} {rule.What} checked, {failures.Count} {rule.Problem}.");

        if (verdicts.Count == 0) {
            WriteError(rule.Name, $"No {rule.What} checked");
        }

        if (failures.Count > 0) {
            WriteError(rule.Name, $"{failures.Count} {rule.What} {rule.Problem}");
            failures.ForEach(Console.WriteLine);
        }

        return verdicts.Count > 0 && failures.Count == 0;
    }

    /// <summary>
    /// Prints the message as an error annotation of GitHub Actions under the title.
    /// </summary>
    private static void WriteError(string title, string message) =>
        Console.WriteLine($"::error title={title}::{message}");

    /// <summary>
    /// A rule of the tool.
    /// </summary>
    /// <param name="Name">The name that runs the rule alone and that titles its error annotation.</param>
    /// <param name="What">What the rule checks, as its printed lines name it.</param>
    /// <param name="Problem">The problem that a checked item fails with, as its printed lines name it.</param>
    /// <param name="Check">The check of the syntax trees of the files, or of the compiled projects.</param>
    private sealed record Rule(string Name, string What, string Problem,
        Func<IReadOnlyList<SyntaxTree>, Lazy<IProjects>, IEnumerable<Verdict>> Check) {
        /// <summary>
        /// A rule that checks one syntax tree at a time.
        /// </summary>
        public Rule(string name, string what, string problem, Func<SyntaxTree, IEnumerable<Verdict>> check)
            : this(name, what, problem, (trees, _) => trees.SelectMany(check)) {
        }
    }
}