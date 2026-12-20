global using Verdict = (string Location, bool Ok);
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

// Usage: CSharpRules <rule> <file list> [projects folder] [publish folder], where the rule is blank-lines,
// doc-comments, layers, method-length, nesting, static-state, catch-types, type-cycles, one-type-per-file,
// single-letter-names, qualification, using-directives, operator-placement, comments or names. Checks every .cs file
// named in the list, one path per line, with the rule named by the first argument. A syntax rule parses the files with
// DEBUG defined, as the Debug build compiles them. A compilation rule (layers, catch-types, type-cycles, qualification)
// needs the projects folder that csharp_projects.sh wrote, and judges the files in the compilations of those projects.
// layers also reads the publish folder that the script wrote, and judges the markup files named in the list as well.
// The syntax rules comments and names judge nothing. Each needs an output file in place of the projects folder, and
// appends the comments, or the declared names and string literals, of each file to it for the writing checks. Prints
// each failure as "file(line): ..." and exits 1 on any failure, on a syntax or compile error in a file and on a run
// that checks nothing. Exits 2 on an unknown rule or a missing argument.

// The writer of the output file for the rules comments and names. Lazy reads the path from the arguments when one of
// those rules checks its first file, and the check of the arguments below runs before that.
Lazy<IRecordWriter> output = new(() => new RecordFile(args[2]));
Dictionary<string, (string What, string Problem, Func<SyntaxTree, IEnumerable<Verdict>>? Syntax,
    Func<Projects, IEnumerable<Verdict>>? Compiled)> rules = new() {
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
            "that are missing or unsupported, or that end a line above their right operand", OperatorPlacement.Check,
            null),
        [Comments.Rule] = ("comments", "left out of the output file", tree => Comments.Check(tree, output.Value),
            null),
        [Names.Rule] = ("declared names and string literals", "left out of the output file",
            tree => Names.Check(tree, output.Value), null),
    };
string? wrongCall = args switch {
    [] => "Missing argument: the rule",
    [string name, ..] when !rules.ContainsKey(name) => $"Unknown rule {name}",
    [_] => "Missing argument: the file list",
    [Comments.Rule or Names.Rule, _] => $"Missing argument: the output file that {args[0]} writes",
    [string name, _] when rules[name].Compiled != null => $"Missing argument: the projects folder that {name} needs",
    _ => null,
};

if (wrongCall != null) {
    WriteError(wrongCall);
    return 2;
}

var rule = rules[args[0]];
string[] listed = File.ReadAllLines(args[1]).Select(line => line.Trim()).ToArray();
string[] files = listed.Where(line => line.EndsWith(".cs", StringComparison.Ordinal)).ToArray();
List<string> errors = [];
List<Verdict> verdicts = [];
string errorKind = "syntax errors";

if (rule.Compiled == null) {
    CSharpParseOptions options = CSharpParseOptions.Default.WithPreprocessorSymbols("DEBUG");

    foreach (string file in files) {
        SyntaxTree tree = CSharpSyntaxTree.ParseText(File.ReadAllText(file), options, file);
        errors.AddRange(Projects.Errors(tree.GetDiagnostics()));
        verdicts.AddRange(rule.Syntax!(tree));
    }
} else {
    Projects projects = Projects.Load(args[2], files, listed.Where(Markup.IsMarkup).ToList(),
        args.ElementAtOrDefault(3));
    errorKind = "errors";
    errors.AddRange(projects.Problems);
    verdicts.AddRange(rule.Compiled(projects));
}

List<string> failures = verdicts.Where(verdict => !verdict.Ok).Select(verdict => verdict.Location).ToList();
Console.WriteLine($"{verdicts.Count} {rule.What} checked in {files.Length} C# files.");
string failing = $"{rule.What} {rule.Problem}";
int status = 0;

if (errors.Count > 0) {
    WriteError($"{errors.Count} {errorKind}, so the check cannot be trusted");
    errors.ForEach(Console.WriteLine);
    status = 1;
}

if (verdicts.Count == 0) {
    WriteError($"No {rule.What} checked");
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

// Prints the message as an error annotation of GitHub Actions.
static void WriteError(string message) => Console.WriteLine($"::error::{message}");