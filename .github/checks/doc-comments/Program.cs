using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

// Usage: DocComments <file list>
// Checks every .cs file named in the list, one path per line. Every type and every member of a
// type needs a /// comment with a <summary> that has text, or an <inheritdoc/>, whatever its
// visibility. A partial type needs one on at least one of its parts. The files are parsed with
// DEBUG defined, as the Debug build compiles them.
CSharpParseOptions options = CSharpParseOptions.Default
    .WithPreprocessorSymbols("DEBUG")
    .WithDocumentationMode(DocumentationMode.Parse);
string[] files = File.ReadAllLines(args[0])
    .Select(line => line.Trim())
    .Where(line => line.EndsWith(".cs", StringComparison.Ordinal))
    .ToArray();
List<string> missing = [];
List<string> errors = [];
Dictionary<string, (string Location, string Kind, bool Documented)> partialTypes = [];
Dictionary<string, int> kinds = [];
int checkedCount = 0;

foreach (string file in files) {
    SyntaxTree tree = CSharpSyntaxTree.ParseText(File.ReadAllText(file), options, file);
    errors.AddRange(tree.GetDiagnostics()
        .Where(item => item.Severity == DiagnosticSeverity.Error)
        .Select(item => item.ToString()));

    foreach (MemberDeclarationSyntax member in
        tree.GetRoot().DescendantNodes().OfType<MemberDeclarationSyntax>()) {
        if (member is BaseNamespaceDeclarationSyntax or GlobalStatementSyntax) {
            continue;
        }
        string kind = Kind(member);
        string name = string.Join(".", member.Ancestors().OfType<BaseTypeDeclarationSyntax>()
            .Reverse().Select(TypeName).Append(Name(member)));
        SyntaxNodeOrToken start = member.ChildNodesAndTokens()
            .First(part => !part.IsKind(SyntaxKind.AttributeList));
        int line = tree.GetLineSpan(start.Span).StartLinePosition.Line + 1;
        string location = $"{file}({line}): {kind} {name}";
        bool documented = Documented(member);

        if (member is TypeDeclarationSyntax type && type.Modifiers.Any(SyntaxKind.PartialKeyword)) {
            string key = string.Join(".", member.Ancestors().OfType<BaseNamespaceDeclarationSyntax>()
                .Reverse().Select(space => space.Name.ToString()).Append(name));

            if (partialTypes.TryGetValue(key, out var known)) {
                partialTypes[key] = known with { Documented = known.Documented || documented };
            } else {
                partialTypes[key] = (location, kind, documented);
            }
            continue;
        }
        Count(kind);

        if (!documented) {
            missing.Add(location);
        }
    }
}

foreach ((string Location, string Kind, bool Documented) type in partialTypes.Values) {
    Count(type.Kind);

    if (!type.Documented) {
        missing.Add(type.Location + " (no part has a comment)");
    }
}
Console.WriteLine($"{checkedCount} types and members checked in {files.Length} C# files, by kind:");

foreach (KeyValuePair<string, int> entry in kinds.OrderByDescending(entry => entry.Value)) {
    Console.WriteLine($"    {entry.Key} {entry.Value}");
}
int status = 0;

if (errors.Count > 0) {
    Console.WriteLine($"::error::{errors.Count} syntax errors, so the check cannot be trusted");
    errors.ForEach(Console.WriteLine);
    status = 1;
}

if (checkedCount == 0) {
    Console.WriteLine("::error::No type or member was checked");
    status = 1;
}

if (missing.Count > 0) {
    Console.WriteLine($"::error::{missing.Count} types or members without a /// documentation comment");
    missing.ForEach(Console.WriteLine);
    status = 1;
}

if (status == 0) {
    Console.WriteLine("Every type and member has a /// documentation comment.");
}
return status;

void Count(string kind) {
    kinds[kind] = kinds.GetValueOrDefault(kind) + 1;
    checkedCount++;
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

static string Kind(MemberDeclarationSyntax member) => member switch {
    ClassDeclarationSyntax => "class",
    StructDeclarationSyntax => "struct",
    RecordDeclarationSyntax record =>
        record.ClassOrStructKeyword.IsKind(SyntaxKind.StructKeyword) ? "record struct" : "record",
    InterfaceDeclarationSyntax => "interface",
    EnumDeclarationSyntax => "enum",
    EnumMemberDeclarationSyntax => "enum member",
    DelegateDeclarationSyntax => "delegate",
    FieldDeclarationSyntax field => field.Modifiers.Any(SyntaxKind.ConstKeyword) ? "constant" : "field",
    EventFieldDeclarationSyntax or EventDeclarationSyntax => "event",
    PropertyDeclarationSyntax => "property",
    IndexerDeclarationSyntax => "indexer",
    ConstructorDeclarationSyntax constructor =>
        constructor.Modifiers.Any(SyntaxKind.StaticKeyword) ? "static constructor" : "constructor",
    DestructorDeclarationSyntax => "finalizer",
    MethodDeclarationSyntax => "method",
    OperatorDeclarationSyntax => "operator",
    ConversionOperatorDeclarationSyntax => "conversion operator",
    _ => member.Kind().ToString(),
};

static string TypeName(BaseTypeDeclarationSyntax type) =>
    type is TypeDeclarationSyntax { TypeParameterList: { } list }
        ? $"{type.Identifier.Text}<{string.Join(",", list.Parameters.Select(item => item.Identifier.Text))}>"
        : type.Identifier.Text;

static string Parameters(BaseParameterListSyntax list) =>
    string.Join(", ", list.Parameters.Select(item => item.Type?.ToString() ?? item.ToString()));

static string Name(MemberDeclarationSyntax member) => member switch {
    BaseTypeDeclarationSyntax type => TypeName(type),
    EnumMemberDeclarationSyntax item => item.Identifier.Text,
    DelegateDeclarationSyntax item => item.Identifier.Text,
    BaseFieldDeclarationSyntax item =>
        string.Join(", ", item.Declaration.Variables.Select(variable => variable.Identifier.Text)),
    PropertyDeclarationSyntax item => item.Identifier.Text,
    EventDeclarationSyntax item => item.Identifier.Text,
    IndexerDeclarationSyntax item => $"this[{Parameters(item.ParameterList)}]",
    ConstructorDeclarationSyntax item => $"{item.Identifier.Text}({Parameters(item.ParameterList)})",
    DestructorDeclarationSyntax item => $"~{item.Identifier.Text}()",
    MethodDeclarationSyntax item => $"{item.Identifier.Text}({Parameters(item.ParameterList)})",
    OperatorDeclarationSyntax item => $"operator {item.OperatorToken.Text}({Parameters(item.ParameterList)})",
    ConversionOperatorDeclarationSyntax item =>
        $"{item.ImplicitOrExplicitKeyword.Text} operator {item.Type}({Parameters(item.ParameterList)})",
    _ => member.ToString().Split('\n')[0].Trim(),
};
