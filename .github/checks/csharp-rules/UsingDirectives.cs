using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule using-directives, which enforces two settings of .editorconfig for each file. With
/// dotnet_sort_system_directives_first = true, a using directive that names System or a namespace in it does not
/// follow one of the same kind in its block that names another namespace. With
/// dotnet_separate_import_directive_groups = false, no empty line separates a using directive from the one before it in
/// its block. A block is the using directives of the file or of one namespace. The kinds are those that organizing
/// usings sorts apart, each global or not: namespaces, static usings and aliases. Aliases are sorted by their own name,
/// so the System order does not judge them. A file whose settings are missing or hold another value fails on them.
/// </summary>
internal static class UsingDirectives {
    /// <summary>
    /// The key of the setting that puts the System directives first.
    /// </summary>
    private const string _systemFirstKey = "dotnet_sort_system_directives_first";

    /// <summary>
    /// The key of the setting that separates groups of using directives with empty lines.
    /// </summary>
    private const string _separateGroupsKey = "dotnet_separate_import_directive_groups";

    /// <summary>
    /// The value of a setting that is on.
    /// </summary>
    private const string _on = "true";

    /// <summary>
    /// The value of a setting that is off.
    /// </summary>
    private const string _off = "false";

    /// <summary>
    /// The first part of the name of the namespaces whose directives come first.
    /// </summary>
    private const string _systemNamespace = "System";

    /// <summary>
    /// The values of <see cref="_systemFirstKey"/> that the rule supports.
    /// </summary>
    private static readonly string[] _systemFirstValues = [_on, _off];

    /// <summary>
    /// The values of <see cref="_separateGroupsKey"/> that the rule supports.
    /// </summary>
    private static readonly string[] _separateGroupsValues = [_off, _on];

    /// <summary>
    /// The verdicts on the file's two settings and, when both hold a supported value, on each using directive of the
    /// tree, with its file, line, text and problems, and whether it has none.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) {
        string? systemFirst = EditorConfigSettings.Value(tree.FilePath, _systemFirstKey);
        return EditorConfigSettings.WhenSupported([
            EditorConfigSettings.Judge(tree.FilePath, _systemFirstKey, _systemFirstValues),
            EditorConfigSettings.Judge(tree.FilePath, _separateGroupsKey, _separateGroupsValues),
        ], () => Directives(tree, systemFirst is _on));
    }

    /// <summary>
    /// The verdict on each using directive of the tree.
    /// </summary>
    private static IEnumerable<Verdict> Directives(SyntaxTree tree, bool systemFirst) => tree.GetRoot()
        .DescendantNodesAndSelf()
        .Select(Block)
        .SelectMany(block => block.Select((_, index) => Judge(tree, block, index, systemFirst)));

    /// <summary>
    /// The using directives of a file or a namespace, and none for any other node.
    /// </summary>
    private static SyntaxList<UsingDirectiveSyntax> Block(SyntaxNode node) => node switch {
        CompilationUnitSyntax unit => unit.Usings,
        BaseNamespaceDeclarationSyntax declaration => declaration.Usings,
        _ => default,
    };

    /// <summary>
    /// The failure line of the directive at the index of its block, which names its problems, and whether it has none.
    /// </summary>
    private static Verdict Judge(SyntaxTree tree, SyntaxList<UsingDirectiveSyntax> block, int index, bool systemFirst) {
        var directive = block[index];
        (bool Fails, string Problem)[] checks = [
            (index > 0 && FollowsEmptyLine(tree, block[index - 1], directive), "follows an empty line"),
            (systemFirst && FollowsOtherNamespace(block, index),
                "follows a directive of the same kind that names another namespace"),
        ];
        List<string> problems = [.. checks.Where(static check => check.Fails).Select(static check => check.Problem)];
        return ($"{Lines.Location(directive)}: {Lines.FirstLine(directive)} that {string.Join(" and ", problems)}",
            problems.Count == 0);
    }

    /// <summary>
    /// True when a line with nothing but white space lies between the earlier directive and the directive.
    /// </summary>
    private static bool FollowsEmptyLine(SyntaxTree tree, UsingDirectiveSyntax earlier,
        UsingDirectiveSyntax directive) {
        int first = Lines.Line(tree, earlier.GetLastToken().Span);
        int last = Lines.Line(tree, directive.GetFirstToken().Span) - 1;
        return Enumerable.Range(first, Math.Max(0, last - first))
            .Any(line => string.IsNullOrWhiteSpace(tree.GetText().Lines[line].ToString()));
    }

    /// <summary>
    /// True when the directive at the index names System or a namespace in it, and an earlier directive of the same
    /// kind in its block names another namespace.
    /// </summary>
    private static bool FollowsOtherNamespace(SyntaxList<UsingDirectiveSyntax> block, int index) =>
        IsSystem(block[index])
        && block.Take(index).Any(earlier => !IsSystem(earlier) && SortKind(earlier) == SortKind(block[index]));

    /// <summary>
    /// True when the directive is no alias and the first part of the name it uses is System.
    /// </summary>
    private static bool IsSystem(UsingDirectiveSyntax directive) =>
        directive.Alias == null && FirstName(directive) is _systemNamespace;

    /// <summary>
    /// The first part of the name that the directive uses, after any global::, or null for a directive without a name.
    /// </summary>
    private static string? FirstName(UsingDirectiveSyntax directive) => directive.Name?.DescendantNodesAndSelf()
        .OfType<IdentifierNameSyntax>()
        .FirstOrDefault(static name => !name.Identifier.IsKind(SyntaxKind.GlobalKeyword))?.Identifier.ValueText;

    /// <summary>
    /// The kind of a directive that organizing usings sorts apart: whether it is global, static and an alias.
    /// </summary>
    private static (bool Global, bool Static, bool Alias) SortKind(UsingDirectiveSyntax directive) => (
        directive.GlobalKeyword.IsKind(SyntaxKind.GlobalKeyword),
        directive.StaticKeyword.IsKind(SyntaxKind.StaticKeyword),
        directive.Alias != null);
}