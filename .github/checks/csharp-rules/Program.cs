using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Items = System.Collections.Generic.IEnumerable<(string Location, bool Ok)>;

// Usage: CSharpRules <rule> <file list> [projects folder], where the rule is blank-lines, doc-comments, logic-ui,
// method-length, nesting, static-state, catch-types, type-cycles, one-type-per-file or single-letter-names.
// Checks every .cs file named in the list, one path per line, with the rule named by the first argument. A syntax
// rule parses the files with DEBUG defined, as the Debug build compiles them. A compilation rule (logic-ui,
// catch-types, type-cycles) needs the projects folder that csharp_projects.sh wrote, and judges the files in the
// compilations of those projects. Prints
// each failure as "file(line): ..." and exits 1 when there is one, when a file has a syntax or compile error or when
// nothing was checked. Exits 2 on an unknown rule or a missing argument.
Dictionary<string, (string What, string Problem, Func<SyntaxTree, Items>? Syntax, Func<Projects, Items>? Compiled)>
    rules = new() {
        ["blank-lines"] = ("statements that open a scoped block", "without an empty line before them",
            BlankLines.Check, null),
        ["doc-comments"] = ("types and members", "without a /// documentation comment", DocComments.Check, null),
        ["logic-ui"] = ("names and expressions outside the view layer", "that resolve to Avalonia",
            null, LogicUi.Check),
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
    };
string? wrongCall = args switch {
    [] => "Missing argument: the rule",
    [string name, ..] when !rules.ContainsKey(name) => $"Unknown rule {name}",
    [_] => "Missing argument: the file list",
    [string name, _] when rules[name].Compiled != null => $"Missing argument: the projects folder that {name} needs",
    _ => null,
};

if (wrongCall != null) {
    Console.WriteLine($"::error::{wrongCall}");
    return 2;
}

var rule = rules[args[0]];
string[] files = File.ReadAllLines(args[1])
    .Select(line => line.Trim())
    .Where(line => line.EndsWith(".cs", StringComparison.Ordinal))
    .ToArray();
List<string> errors = [];
List<(string Location, bool Ok)> items = [];
string errorKind = "syntax errors";

if (rule.Compiled == null) {
    CSharpParseOptions options = CSharpParseOptions.Default.WithPreprocessorSymbols("DEBUG");

    foreach (string file in files) {
        SyntaxTree tree = CSharpSyntaxTree.ParseText(File.ReadAllText(file), options, file);
        errors.AddRange(tree.GetDiagnostics()
            .Where(item => item.Severity == DiagnosticSeverity.Error)
            .Select(item => item.ToString()));
        items.AddRange(rule.Syntax!(tree));
    }
} else {
    Projects projects = Projects.Load(args[2], files);
    errorKind = "errors";
    errors.AddRange(projects.Problems);
    items.AddRange(rule.Compiled(projects));
}

List<string> failures = items.Where(item => !item.Ok).Select(item => item.Location).ToList();
Console.WriteLine($"{items.Count} {rule.What} checked in {files.Length} C# files.");
int status = 0;

if (errors.Count > 0) {
    Console.WriteLine($"::error::{errors.Count} {errorKind}, so the check cannot be trusted");
    errors.ForEach(Console.WriteLine);
    status = 1;
}

if (items.Count == 0) {
    Console.WriteLine($"::error::No {rule.What} checked");
    status = 1;
}

if (failures.Count > 0) {
    Console.WriteLine($"::error::{failures.Count} {rule.What} {rule.Problem}");
    failures.ForEach(Console.WriteLine);
    status = 1;
}

if (status == 0) {
    Console.WriteLine($"No {rule.What} {rule.Problem}.");
}

return status;