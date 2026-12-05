using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

// Usage: BlankLines <file list>
// Checks every .cs file named in the list, one path per line, with BlankLineRule: each statement
// that opens a scoped block has an empty line before it, or before the comment and preprocessor
// lines directly above it. The files are parsed with DEBUG defined, as the Debug build compiles
// them, so a statement in an #else branch of #if DEBUG is not checked.
CSharpParseOptions options = CSharpParseOptions.Default.WithPreprocessorSymbols("DEBUG");
string[] files = File.ReadAllLines(args[0])
    .Select(line => line.Trim())
    .Where(line => line.EndsWith(".cs", StringComparison.Ordinal))
    .ToArray();
List<string> missing = [];
List<string> errors = [];
int checkedCount = 0;

foreach (string file in files) {
    string text = File.ReadAllText(file);
    SyntaxTree tree = CSharpSyntaxTree.ParseText(text, options, file);
    errors.AddRange(tree.GetDiagnostics()
        .Where(item => item.Severity == DiagnosticSeverity.Error)
        .Select(item => item.ToString()));
    string[] lines = text.Split('\n').Select(line => line.TrimEnd('\r')).ToArray();

    foreach (BlankLineRule.Finding finding in BlankLineRule.Find(tree, lines)) {
        checkedCount++;

        if (finding.Missing) {
            missing.Add($"{file}({finding.Line + 1}): {finding.Kind}");
        }
    }
}

Console.WriteLine($"{checkedCount} statements that open a scoped block checked in {files.Length} C# files.");
int status = 0;

if (errors.Count > 0) {
    Console.WriteLine($"::error::{errors.Count} syntax errors, so the check cannot be trusted");
    errors.ForEach(Console.WriteLine);
    status = 1;
}

if (checkedCount == 0) {
    Console.WriteLine("::error::No statement was checked");
    status = 1;
}

if (missing.Count > 0) {
    Console.WriteLine($"::error::{missing.Count} statements without an empty line before them");
    missing.ForEach(Console.WriteLine);
    status = 1;
}

if (status == 0) {
    Console.WriteLine("Every statement that opens a scoped block has an empty line before it.");
}

return status;
