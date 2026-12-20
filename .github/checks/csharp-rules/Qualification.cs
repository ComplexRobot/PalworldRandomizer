using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule qualification, which enforces dotnet_style_qualification_for_field, _property, _method and _event of
/// .editorconfig for each tracked file. With false, a member access through this. fails unless the member's name alone
/// would mean something else at that place: a local, a parameter, a range variable or a local function of the same
/// name, or nothing, as for an extension method. An invoked member is bound alone with its arguments. The message names
/// the setting of the member's kind. A file whose four settings are not all present with a supported value fails on
/// them.
/// </summary>
internal static class Qualification {
    /// <summary>
    /// The start of the key of each setting, which ends with the kind of member it judges.
    /// </summary>
    private const string _keyStart = "dotnet_style_qualification_for_";

    /// <summary>
    /// The value of a setting that rejects this. where it is not needed.
    /// </summary>
    private const string _unqualified = "false";

    /// <summary>
    /// The word for a field, the one kind of member that <see cref="DeclarationKinds"/> lacks.
    /// </summary>
    private const string _field = "field";

    /// <summary>
    /// The kinds of member that the settings judge, each with a setting of its own.
    /// </summary>
    private static readonly string[] _kinds =
        [_field, DeclarationKinds.Property, DeclarationKinds.Method, DeclarationKinds.Event];

    /// <summary>
    /// The values of the settings that the rule supports.
    /// </summary>
    private static readonly string[] _supported = [_unqualified, "true"];

    /// <summary>
    /// Yields the verdicts on the four settings of each tracked file and, when they all hold a supported value, on each
    /// access through this. in it, with its file, line, member kind and name, and whether this. is needed.
    /// </summary>
    public static IEnumerable<Verdict> Check(Projects projects) => projects.TrackedTrees().SelectMany(Judge);

    /// <summary>
    /// The verdicts on the file's settings and, when they hold a supported value, on its accesses through this.
    /// </summary>
    private static IEnumerable<Verdict> Judge(TrackedTree file) => EditorConfigSettings.WhenSupported(
        [.. _kinds.Select(kind => EditorConfigSettings.Judge(file.Tree.FilePath, _keyStart + kind, _supported))],
        () => file.Tree.GetRoot().DescendantNodes()
            .OfType<MemberAccessExpressionSyntax>()
            .Where(static access => access.Expression is ThisExpressionSyntax)
            .Select(access => JudgeAccess(file.Model, access)));

    /// <summary>
    /// The failure line of an access through this., and whether this. is needed: the access without this., bound at
    /// the place of this., does not mean the member. An access whose member the compiler cannot resolve passes, as its
    /// compile error already fails the check.
    /// </summary>
    private static Verdict JudgeAccess(SemanticModel model, MemberAccessExpressionSyntax access) {
        var member = Symbols.Resolved(model.GetSymbolInfo(access.Name));
        var alone = model.GetSpeculativeSymbolInfo(access.SpanStart, Unqualified(access),
            SpeculativeBindingOption.BindAsExpression);
        return ($"{Lines.Location(access)}: {KindOf(member)} {access.Name} qualified with this., which "
                + $"{_keyStart}{KindOf(member)} = {_unqualified} rejects where no local or parameter hides the name",
            member == null || !Meanings(alone).Contains(member.OriginalDefinition, SymbolEqualityComparer.Default));
    }

    /// <summary>
    /// The access without this.: the invocation of the member's name alone when the access is invoked, or else the
    /// name alone.
    /// </summary>
    private static ExpressionSyntax Unqualified(MemberAccessExpressionSyntax access) =>
        access.Parent is InvocationExpressionSyntax invocation && invocation.Expression == access
            ? invocation.WithExpression(access.Name.WithoutTrivia())
            : access.Name.WithoutTrivia();

    /// <summary>
    /// The symbol that a binding picked and its candidates, each as its original definition.
    /// </summary>
    private static IEnumerable<ISymbol> Meanings(SymbolInfo info) {
        IEnumerable<ISymbol?> bound = [info.Symbol, .. info.CandidateSymbols];
        return bound.OfType<ISymbol>().Select(static symbol => symbol.OriginalDefinition);
    }

    /// <summary>
    /// The kind of member whose setting judges the member, or the symbol kind of any other symbol.
    /// </summary>
    private static string KindOf(ISymbol? member) => member switch {
        IFieldSymbol => _field,
        IPropertySymbol => DeclarationKinds.Property,
        IMethodSymbol => DeclarationKinds.Method,
        IEventSymbol => DeclarationKinds.Event,
        _ => $"{member?.Kind}",
    };
}