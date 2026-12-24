using System.Text.RegularExpressions;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule abbreviations. No declared name holds an abbreviation that breaks the names rule of CODING_STANDARDS.md,
/// which the patterns of Abbreviations.txt find. Judged are the names that <see cref="Declarations"/> finds, without
/// the I before an interface and the T before a type parameter. The name of a member that overrides another or
/// implements an interface member explicitly is not judged, because the base type or the interface declares it.
/// </summary>
internal static class Abbreviations {
    /// <summary>
    /// The pattern that matches a name where one of the lines matches. A line that starts with # is a comment, and an
    /// empty one holds no pattern.
    /// </summary>
    public static Regex Pattern(IEnumerable<string> lines) =>
        new(string.Join('|', lines.Where(line => line is [not '#', ..])));

    /// <summary>
    /// Yields each judged name of the tree, with its file, line, kind and text, and whether it has no part that the
    /// pattern matches.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree, Regex pattern) => tree.GetRoot().DescendantNodes()
        .Where(node => !IsDeclaredElsewhere(node))
        .Select(node => (Node: node, Declared: Declarations.Declared(node)))
        .Where(item => item.Declared.Name.ValueText.Length > 0)
        .Select(item => (
            $"{Lines.Location(tree, item.Declared.Name.Span)}: {item.Declared.Kind} {item.Declared.Name.ValueText}",
            !pattern.IsMatch(WithoutPrefix(item.Node, item.Declared.Name.ValueText))));

    /// <summary>
    /// The name that the node declares, without the I of an interface or the T of a type parameter before a capital.
    /// </summary>
    private static string WithoutPrefix(SyntaxNode node, string name) => (node, name) switch {
        (InterfaceDeclarationSyntax, ['I', >= 'A' and <= 'Z', ..]) => name[1..],
        (TypeParameterSyntax, ['T', >= 'A' and <= 'Z', ..]) => name[1..],
        _ => name,
    };

    /// <summary>
    /// Whether the node declares a name that another type declares. Such a node is a member that overrides another or
    /// implements an interface member explicitly, or a variable of a field-like event that overrides another.
    /// </summary>
    private static bool IsDeclaredElsewhere(SyntaxNode node) => node switch {
        VariableDeclaratorSyntax { Parent.Parent: EventFieldDeclarationSyntax eventField } => IsOverride(eventField),
        MethodDeclarationSyntax { ExplicitInterfaceSpecifier: not null }
            or BasePropertyDeclarationSyntax { ExplicitInterfaceSpecifier: not null } => true,
        MemberDeclarationSyntax member => IsOverride(member),
        _ => false,
    };

    /// <summary>
    /// Whether the member overrides a member of its base type.
    /// </summary>
    private static bool IsOverride(MemberDeclarationSyntax member) => member.Modifiers.Any(SyntaxKind.OverrideKeyword);
}