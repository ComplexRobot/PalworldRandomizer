using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

/// <summary>
/// The entry point of the C# rules tool, which runs the rules and prints what they found.
/// </summary>
internal static class Program {
    /// <summary>
    /// The number of arguments that the tool takes.
    /// </summary>
    private const int _argumentCount = 3;

    /// <summary>
    /// Usage: CSharpRules &lt;all or a rule&gt; &lt;file list&gt; &lt;projects folder&gt;. Checks every .cs file named
    /// in the list, each path followed by a NUL character as git ls-files -z writes it, with the rule of
    /// <see cref="RuleList"/> that the first argument names or with each of them, whatever the rules before it found.
    /// Parses the files with DEBUG defined, as the Debug build compiles them. The rules catch-types and type-cycles
    /// judge the files in the compilations of the projects that csharp_projects.sh described in the projects folder.
    /// Prints each failure as "file(line): ..." under an error annotation of its rule. Exits 1 on any failure, on a
    /// rule that checks nothing and on a syntax or compile error in a file, and 2 on an unknown rule or another number
    /// of arguments.
    /// </summary>
    private static int Main(string[] args) {
        List<Rule> rules = args.Length == _argumentCount ? RuleList.Named(args[0]) : [];

        if (rules.Count == 0) {
            WriteError("Usage", $"CSharpRules <{RuleList.EveryRule} or a rule> <file list> <projects folder>");
            return 2;
        }

        string[] files = [.. File.ReadAllText(args[1]).Split('\0')
            .Where(path => path.EndsWith(".cs", StringComparison.Ordinal))];
        List<SyntaxTree> trees = [.. files.Select(Parse)];
        Lazy<IProjects> projects = new(() => Projects.Load(args[2], files));
        Console.WriteLine($"{files.Length} C# files.");
        int failed = rules.Count(rule => !Passes(rule, [.. rule.Check(trees, projects)]));
        List<string> errors = [.. trees.SelectMany(tree => CompileErrors.Among(tree.GetDiagnostics()))
            .Concat(projects.IsValueCreated ? projects.Value.Problems : [])
            .Distinct()];

        if (errors.Count > 0) {
            WriteError("C# rules", $"{errors.Count} errors in the files or projects, so no rule can be trusted",
                errors);
        }

        return failed + errors.Count > 0 ? 1 : 0;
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
        List<string> failures = [.. verdicts.Where(verdict => !verdict.Ok).Select(verdict => verdict.Line)];
        Console.WriteLine($"{rule.Name}: {verdicts.Count} {rule.What} checked, {failures.Count} {rule.Problem}.");

        if (verdicts.Count == 0) {
            WriteError(rule.Name, $"No {rule.What} checked");
        }

        if (failures.Count > 0) {
            WriteError(rule.Name, $"{failures.Count} {rule.What} {rule.Problem}", failures);
        }

        return verdicts.Count > 0 && failures.Count == 0;
    }

    /// <summary>
    /// Prints the message as an error annotation of GitHub Actions under the title, and the lines below it.
    /// </summary>
    private static void WriteError(string title, string message, params IEnumerable<string> lines) =>
        Console.WriteLine(string.Join('\n', lines.Prepend($"::error title={title}::{message}")));
}