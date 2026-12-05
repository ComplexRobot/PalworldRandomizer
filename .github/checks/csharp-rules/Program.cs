using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

// Usage: CSharpRules <blank-lines or doc-comments> <file list>
// Checks every .cs file named in the list, one path per line, with the rule named by the first argument. The files
// are parsed with DEBUG defined, as the Debug build compiles them. Prints each failure as "file(line): ..." and fails
// when there is one, when a file has a syntax error or when nothing was checked.
(string What, string Need, Func<SyntaxTree, IEnumerable<(string Location, bool Ok)>> Check) rule = args[0] switch {
    "blank-lines" => ("statements that open a scoped block", "an empty line before them", BlankLines),
    "doc-comments" => ("types and members", "a /// documentation comment", DocComments),
    _ => throw new ArgumentException($"Unknown rule {args[0]}"),
};
CSharpParseOptions options = CSharpParseOptions.Default.WithPreprocessorSymbols("DEBUG");
string[] files = File.ReadAllLines(args[1])
    .Select(line => line.Trim())
    .Where(line => line.EndsWith(".cs", StringComparison.Ordinal))
    .ToArray();
List<string> missing = [];
List<string> errors = [];
int checkedCount = 0;

foreach (string file in files) {
    SyntaxTree tree = CSharpSyntaxTree.ParseText(File.ReadAllText(file), options, file);
    errors.AddRange(tree.GetDiagnostics()
        .Where(item => item.Severity == DiagnosticSeverity.Error)
        .Select(item => item.ToString()));

    foreach ((string location, bool ok) in rule.Check(tree)) {
        checkedCount++;

        if (!ok) {
            missing.Add(location);
        }
    }
}

Console.WriteLine($"{checkedCount} {rule.What} checked in {files.Length} C# files.");
int status = 0;

if (errors.Count > 0) {
    Console.WriteLine($"::error::{errors.Count} syntax errors, so the check cannot be trusted");
    errors.ForEach(Console.WriteLine);
    status = 1;
}

if (checkedCount == 0) {
    Console.WriteLine($"::error::No {rule.What} checked");
    status = 1;
}

if (missing.Count > 0) {
    Console.WriteLine($"::error::{missing.Count} {rule.What} without {rule.Need}");
    missing.ForEach(Console.WriteLine);
    status = 1;
}

if (status == 0) {
    Console.WriteLine($"No {rule.What} without {rule.Need}.");
}

return status;

// Every if, for, foreach, while, do, switch, try, using with a body, lock, fixed, checked, unchecked and bare block
// statement has an empty line before it, or before the // comment and # directive lines directly above it. None is
// needed for the first statement of a block or switch section, the if of an else if, the body of another statement
// without braces, a statement that does not start its line, or one with only such lines above it in the file.
static IEnumerable<(string Location, bool Ok)> BlankLines(SyntaxTree tree) {
    string[] lines = tree.GetText().Lines.Select(line => line.ToString()).ToArray();

    foreach (StatementSyntax statement in tree.GetRoot().DescendantNodes().OfType<StatementSyntax>()) {
        string? kind = BlockKind(statement);

        if (kind == null) {
            continue;
        }

        FileLinePositionSpan start = tree.GetLineSpan(statement.GetFirstToken().Span);
        int line = start.StartLinePosition.Line;
        int top = line;

        while (top > 0 && lines[top - 1].TrimStart() is ['/', '/', ..] or ['#', ..]) {
            top--;
        }

        bool required = !IsFirst(statement)
            && lines[line].Length - lines[line].TrimStart().Length == start.StartLinePosition.Character
            && top > 0;
        yield return ($"{tree.FilePath}({line + 1}): {kind}", !required || lines[top - 1].Trim().Length == 0);
    }
}

// The keyword of a statement that opens a scoped block, "block" for a bare block, or null for any other statement.
static string? BlockKind(StatementSyntax statement) => statement switch {
    IfStatementSyntax => "if",
    ForStatementSyntax => "for",
    CommonForEachStatementSyntax => "foreach",
    WhileStatementSyntax => "while",
    DoStatementSyntax => "do",
    SwitchStatementSyntax => "switch",
    TryStatementSyntax => "try",
    UsingStatementSyntax => "using",
    LockStatementSyntax => "lock",
    FixedStatementSyntax => "fixed",
    CheckedStatementSyntax item => item.Keyword.Text,
    BlockSyntax { Parent: BlockSyntax or SwitchSectionSyntax } => "block",
    _ => null,
};

// True when the statement is first in its block, switch section or the top level, or is not directly in one.
static bool IsFirst(StatementSyntax statement) => statement.Parent switch {
    BlockSyntax block => block.Statements[0] == statement,
    SwitchSectionSyntax section => section.Statements[0] == statement,
    GlobalStatementSyntax global => global.Parent is CompilationUnitSyntax unit
        && unit.Members.OfType<GlobalStatementSyntax>().First() == global,
    _ => true,
};

// Every type and every member of a type has a /// comment with a <summary> that has text, or an <inheritdoc/>,
// whatever its visibility. Each part of a partial type needs its own. Local functions, lambdas, accessors,
// parameters and namespaces need none.
static IEnumerable<(string Location, bool Ok)> DocComments(SyntaxTree tree) {
    foreach (MemberDeclarationSyntax member in tree.GetRoot().DescendantNodes().OfType<MemberDeclarationSyntax>()) {
        if (member is BaseNamespaceDeclarationSyntax or GlobalStatementSyntax) {
            continue;
        }

        string name = string.Join(".", member.Ancestors().OfType<BaseTypeDeclarationSyntax>()
            .Reverse().Select(TypeName).Append(Name(member)));
        SyntaxNodeOrToken start = member.ChildNodesAndTokens().First(part => !part.IsKind(SyntaxKind.AttributeList));
        int line = tree.GetLineSpan(start.Span).StartLinePosition.Line + 1;
        yield return ($"{tree.FilePath}({line}): {Kind(member)} {name}", Documented(member));
    }
}

// True when a /// comment before the member has a <summary> with text, or an <inheritdoc>.
static bool Documented(MemberDeclarationSyntax member) => member.GetLeadingTrivia()
    .Where(trivia => trivia.IsKind(SyntaxKind.SingleLineDocumentationCommentTrivia))
    .Select(trivia => (DocumentationCommentTriviaSyntax)trivia.GetStructure()!)
    .SelectMany(comment => comment.Content)
    .Any(node => node switch {
        XmlElementSyntax element => element.StartTag.Name.LocalName.Text switch {
            "summary" => !string.IsNullOrWhiteSpace(
                string.Concat(element.Content.Select(part => part.ToString())).Replace("///", "")),
            "inheritdoc" => true,
            _ => false,
        },
        XmlEmptyElementSyntax empty => empty.Name.LocalName.Text == "inheritdoc",
        _ => false,
    });

// A type prints as its keyword; the member kinds the tracked files lack print as their syntax kind.
static string Kind(MemberDeclarationSyntax member) => member switch {
    TypeDeclarationSyntax type => type.Keyword.Text,
    EnumDeclarationSyntax => "enum",
    EnumMemberDeclarationSyntax => "enum member",
    FieldDeclarationSyntax field => field.Modifiers.Any(SyntaxKind.ConstKeyword) ? "constant" : "field",
    EventFieldDeclarationSyntax => "event",
    PropertyDeclarationSyntax => "property",
    ConstructorDeclarationSyntax => "constructor",
    MethodDeclarationSyntax => "method",
    _ => member.Kind().ToString(),
};

static string TypeName(BaseTypeDeclarationSyntax type) =>
    type is TypeDeclarationSyntax { TypeParameterList: { } list }
        ? $"{type.Identifier.Text}<{string.Join(",", list.Parameters.Select(item => item.Identifier.Text))}>"
        : type.Identifier.Text;

static string Parameters(BaseParameterListSyntax list) =>
    string.Join(", ", list.Parameters.Select(item => item.Type?.ToString() ?? item.ToString()));

// The member kinds the tracked files lack print as the first line of their declaration.
static string Name(MemberDeclarationSyntax member) => member switch {
    BaseTypeDeclarationSyntax type => TypeName(type),
    EnumMemberDeclarationSyntax item => item.Identifier.Text,
    BaseFieldDeclarationSyntax item =>
        string.Join(", ", item.Declaration.Variables.Select(variable => variable.Identifier.Text)),
    PropertyDeclarationSyntax item => item.Identifier.Text,
    ConstructorDeclarationSyntax item => $"{item.Identifier.Text}({Parameters(item.ParameterList)})",
    MethodDeclarationSyntax item => $"{item.Identifier.Text}({Parameters(item.ParameterList)})",
    _ => member.ToString().Split('\n')[0].Trim(),
};