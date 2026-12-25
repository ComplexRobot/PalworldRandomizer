using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The rule method-length. Every method, constructor, accessor, local function and property or indexer with an
/// expression body has about 50 lines at most. Its lines count from the line of its first modifier or of its return
/// type, below its attribute lines and its /// comment, to the line of its closing brace or of the semicolon of an
/// expression body. A lambda counts toward the member it is written in. Top-level statements, operators, conversion
/// operators and destructors are not judged.
/// </summary>
internal static class MethodLength {
    /// <summary>
    /// The number of lines above which a judged member fails.
    /// </summary>
    private const int _maximumLines = 60;

    /// <summary>
    /// The name an indexer and its accessors print with.
    /// </summary>
    private const string _indexer = "indexer";

    /// <summary>
    /// Yields each judged member of the tree, with its file, first line, kind, name and number of lines, and whether it
    /// is short enough.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .Select(node => (Node: node, Name: Name(node)))
        .Where(member => member.Name != null)
        .Select(member => Judge(tree, member.Node, member.Name!));

    /// <summary>
    /// The failure line of a judged member and whether it is short enough.
    /// </summary>
    private static Verdict Judge(SyntaxTree tree, SyntaxNode member, string name) {
        TextSpan start = Lines.DeclarationStart(member);
        int first = Lines.Line(tree, start);
        int last = tree.GetLineSpan(member.GetLastToken().Span).EndLinePosition.Line + 1;
        int length = last - first + 1;
        return ($"{Lines.Location(tree, start)}: {name} is {length} lines", length <= _maximumLines);
    }

    /// <summary>
    /// The kind and name of a member the rule judges, or null for any other node.
    /// </summary>
    private static string? Name(SyntaxNode node) => node switch {
        MethodDeclarationSyntax item => $"{DeclarationKinds.Method} {item.Identifier.Text}",
        ConstructorDeclarationSyntax item => $"{DeclarationKinds.Constructor} {item.Identifier.Text}",
        AccessorDeclarationSyntax item => $"{item.Keyword.Text} accessor of {Owner(item)}",
        LocalFunctionStatementSyntax item => $"{DeclarationKinds.LocalFunction} {item.Identifier.Text}",
        PropertyDeclarationSyntax { ExpressionBody: not null } item =>
            $"{DeclarationKinds.Property} {item.Identifier.Text}",
        IndexerDeclarationSyntax { ExpressionBody: not null } => _indexer,
        _ => null,
    };

    /// <summary>
    /// The name of the property or event an accessor belongs to, or <see cref="_indexer"/>.
    /// </summary>
    private static string Owner(AccessorDeclarationSyntax accessor) => accessor.Parent?.Parent switch {
        PropertyDeclarationSyntax property => property.Identifier.Text,
        EventDeclarationSyntax declaration => declaration.Identifier.Text,
        _ => _indexer,
    };
}