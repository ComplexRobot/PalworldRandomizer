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
    /// The name of the element that takes the documentation of the member it overrides or implements.
    /// </summary>
    private const string _inheritDoc = "inheritdoc";

    /// <summary>
    /// Yields each type and member of the tree, with its file, line, kind and name, and whether it has the comment.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .OfType<MemberDeclarationSyntax>()
        .Where(member => member is not (BaseNamespaceDeclarationSyntax or GlobalStatementSyntax))
        .Select(Judge);

    /// <summary>
    /// The line of a type or member, with its name after those of the types around it, and whether it has the comment.
    /// </summary>
    private static Verdict Judge(MemberDeclarationSyntax member) {
        string name = string.Join(".", member.Ancestors().OfType<BaseTypeDeclarationSyntax>()
            .Reverse().Select(TypeName).Append(Name(member)));
        string location = Lines.Location(member.SyntaxTree, Lines.DeclarationStart(member));
        return ($"{location}: {Kind(member)} {name}", Documented(member));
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
                _inheritDoc => true,
                _ => false,
            },
            XmlEmptyElementSyntax empty => empty.Name.LocalName.Text == _inheritDoc,
            _ => false,
        });

    /// <summary>
    /// A type prints as its keyword; the member kinds the tracked files lack print as their syntax kind.
    /// </summary>
    private static string Kind(MemberDeclarationSyntax member) => member switch {
        TypeDeclarationSyntax type => type.Keyword.Text,
        EnumDeclarationSyntax => "enum",
        EnumMemberDeclarationSyntax => DeclarationKinds.EnumMember,
        FieldDeclarationSyntax field => field.Modifiers.Any(SyntaxKind.ConstKeyword) ? "constant" : "field",
        EventFieldDeclarationSyntax => DeclarationKinds.Event,
        PropertyDeclarationSyntax => DeclarationKinds.Property,
        ConstructorDeclarationSyntax => DeclarationKinds.Constructor,
        MethodDeclarationSyntax => DeclarationKinds.Method,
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
    /// The name followed by the parameter types of the parameter list, separated by commas, in parentheses.
    /// </summary>
    private static string Signature(SyntaxToken name, BaseParameterListSyntax list) =>
        $"{name.Text}({string.Join(", ", list.Parameters.Select(item => item.Type?.ToString() ?? item.ToString()))})";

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
        ConstructorDeclarationSyntax item => Signature(item.Identifier, item.ParameterList),
        MethodDeclarationSyntax item => Signature(item.Identifier, item.ParameterList),
        _ => Lines.FirstLine(member),
    };
}