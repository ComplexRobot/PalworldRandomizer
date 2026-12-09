using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule doc-comments. Every type and every member of a type has a /// comment with a &lt;summary&gt; that has text,
/// or an &lt;inheritdoc/&gt;, whatever its visibility. Each part of a partial type needs its own. Local functions,
/// lambdas, accessors, parameters and namespaces need none.
/// </summary>
internal static class DocComments {
    /// <summary>
    /// Yields each type and member of the tree, with its file, line, kind and name, and whether it has the comment.
    /// </summary>
    public static IEnumerable<(string Location, bool Ok)> Check(SyntaxTree tree) {
        foreach (MemberDeclarationSyntax member in tree.GetRoot().DescendantNodes().OfType<MemberDeclarationSyntax>()) {
            if (member is BaseNamespaceDeclarationSyntax or GlobalStatementSyntax) {
                continue;
            }

            string name = string.Join(".", member.Ancestors().OfType<BaseTypeDeclarationSyntax>()
                .Reverse().Select(TypeName).Append(Name(member)));
            SyntaxNodeOrToken start = member.ChildNodesAndTokens()
                .First(part => !part.IsKind(SyntaxKind.AttributeList));
            int line = tree.GetLineSpan(start.Span).StartLinePosition.Line + 1;
            yield return ($"{tree.FilePath}({line}): {Kind(member)} {name}", Documented(member));
        }
    }

    /// <summary>
    /// True when a /// comment before the member has a &lt;summary&gt; with text, or an &lt;inheritdoc&gt;.
    /// </summary>
    private static bool Documented(MemberDeclarationSyntax member) => member.GetLeadingTrivia()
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

    /// <summary>
    /// A type prints as its keyword; the member kinds the tracked files lack print as their syntax kind.
    /// </summary>
    private static string Kind(MemberDeclarationSyntax member) => member switch {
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

    /// <summary>
    /// The name of a type, with its type parameters in angle brackets.
    /// </summary>
    private static string TypeName(BaseTypeDeclarationSyntax type) =>
        type is TypeDeclarationSyntax { TypeParameterList: { } list }
            ? $"{type.Identifier.Text}<{string.Join(",", list.Parameters.Select(item => item.Identifier.Text))}>"
            : type.Identifier.Text;

    /// <summary>
    /// The parameter types of a parameter list, separated by commas.
    /// </summary>
    private static string Parameters(BaseParameterListSyntax list) =>
        string.Join(", ", list.Parameters.Select(item => item.Type?.ToString() ?? item.ToString()));

    /// <summary>
    /// The name of a member, with the parameter types of a constructor or method. The member kinds the tracked files
    /// lack print as the first line of their declaration.
    /// </summary>
    private static string Name(MemberDeclarationSyntax member) => member switch {
        BaseTypeDeclarationSyntax type => TypeName(type),
        EnumMemberDeclarationSyntax item => item.Identifier.Text,
        BaseFieldDeclarationSyntax item =>
            string.Join(", ", item.Declaration.Variables.Select(variable => variable.Identifier.Text)),
        PropertyDeclarationSyntax item => item.Identifier.Text,
        ConstructorDeclarationSyntax item => $"{item.Identifier.Text}({Parameters(item.ParameterList)})",
        MethodDeclarationSyntax item => $"{item.Identifier.Text}({Parameters(item.ParameterList)})",
        _ => member.ToString().Split('\n')[0].Trim(),
    };
}