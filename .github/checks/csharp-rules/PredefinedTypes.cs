using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule predefined-types, which enforces dotnet_style_predefined_type_for_locals_parameters_members and
/// dotnet_style_predefined_type_for_member_access of .editorconfig for each tracked file, at the places where the
/// analyzer of IDE0049 applies them. A framework type name fails where C# has a keyword for the type: Boolean, SByte,
/// Byte, Int16, UInt16, Int32, UInt32, Int64, UInt64, Single, Double, Decimal, String, Char, Object and Void, and
/// IntPtr and UIntPtr as nint and nuint from C# 11 on a runtime that makes them the same types. A name of one of these
/// types is a name written alone, which the analyzer reads only for the first fifteen, a qualified name such as
/// System.Int32, a member access such as System.Int32 that names the type, or a qualified cref such as System.Int32.
/// The member-access setting judges a name directly left of a member access and every name in a cref, and the other
/// setting judges the rest: locals, parameters, members and every other place. A name passes inside nameof, on the
/// right of a dot, an arrow or ::, on the left of a qualified name, when it is a using alias or when a using alias for
/// its type is in scope, as the analyzer offers that alias instead. A name in a using directive passes unless the
/// directive is an alias and the keyword is nint or nuint, and nint or nuint pass where a local of that name is in
/// scope outside a type context or where the name is the type of a cast that would no longer parse as a cast with the
/// keyword. A file whose two settings are not both present with a supported value fails on them.
/// <para>
/// The rule fails four forms that IDE0049 leaves alone, because there the IDE offers a shorter name under another rule
/// instead of the keyword: Object in Object.ReferenceEquals(a, b) inside a class, String in String.Empty in a file
/// with using static System.String, Int32 in Nullable&lt;Int32&gt;, and Int32 in a qualified name such as
/// System.Collections.Generic.List&lt;Int32&gt;. To fix one, write the keyword in place of the framework name, as in
/// object.ReferenceEquals(a, b) or Nullable&lt;int&gt;, or write the shorter name when it holds no framework name, as
/// in ReferenceEquals(a, b), Empty or int?.
/// </para>
/// </summary>
internal static class PredefinedTypes {
    /// <summary>
    /// The key of the setting for locals, parameters and members, which judges every place that is no member access.
    /// </summary>
    private const string _declarationKey = "dotnet_style_predefined_type_for_locals_parameters_members";

    /// <summary>
    /// The key of the setting for a type name left of a member access or in a cref.
    /// </summary>
    private const string _memberAccessKey = "dotnet_style_predefined_type_for_member_access";

    /// <summary>
    /// The value of a setting that prefers the keyword.
    /// </summary>
    private const string _keywordValue = "true";

    /// <summary>
    /// The name of the operator that names a symbol.
    /// </summary>
    private const string _nameOf = "nameof";

    /// <summary>
    /// The values of the settings that the rule supports.
    /// </summary>
    private static readonly string[] _supported = [_keywordValue];

    /// <summary>
    /// The type names that the analyzer judges when they are written alone.
    /// </summary>
    private static readonly string[] _aloneNames = [
        nameof(Boolean), nameof(SByte), nameof(Byte), nameof(Int16), nameof(UInt16), nameof(Int32), nameof(UInt32),
        nameof(Int64), nameof(UInt64), nameof(Single), nameof(Double), nameof(Decimal), nameof(String), nameof(Char),
        nameof(Object),
    ];

    /// <summary>
    /// Yields the verdicts on the two settings of each tracked file and, when they both hold a supported value, on each
    /// framework name of a type with a keyword in it, with its file, line, text, keyword and setting, and whether the
    /// analyzer leaves it alone.
    /// </summary>
    public static IEnumerable<Verdict> Check(Projects projects) => projects.TrackedTrees().SelectMany(Judge);

    /// <summary>
    /// The verdicts on the file's settings and, when they hold a supported value, on its framework type names.
    /// </summary>
    private static IEnumerable<Verdict> Judge(TrackedTree file) => EditorConfigSettings.WhenSupported(
        [
            EditorConfigSettings.Judge(file.Tree.FilePath, _declarationKey, _supported),
            EditorConfigSettings.Judge(file.Tree.FilePath, _memberAccessKey, _supported),
        ],
        () => file.Tree.GetRoot().DescendantNodes(descendIntoTrivia: true)
            .Select(node => (Node: node, Keyword: Keyword(file.Model, node)))
            .Where(static name => name.Keyword != null)
            .Select(name => JudgeName(file.Model, name.Node, name.Keyword!)));

    /// <summary>
    /// The keyword of the type that the node names with a framework name, or null when the node is none of the names
    /// that the analyzer reads or names no type with a keyword.
    /// </summary>
    private static string? Keyword(SemanticModel model, SyntaxNode node) => node switch {
        IdentifierNameSyntax name when _aloneNames.Contains(name.Identifier.ValueText) && !IsRightSide(name) =>
            KeywordOf(model, model.GetSymbolInfo(name).Symbol),
        QualifiedNameSyntax or AliasQualifiedNameSyntax when !IsRightSide((NameSyntax)node) =>
            KeywordOf(model, model.GetSymbolInfo(node).Symbol),
        MemberAccessExpressionSyntax access when access.IsKind(SyntaxKind.SimpleMemberAccessExpression)
            && !IsRightSide(access) => KeywordOf(model, model.GetSymbolInfo(access).Symbol),
        QualifiedCrefSyntax { Member: NameMemberCrefSyntax member } =>
            KeywordOf(model, model.GetSymbolInfo(member.Name).Symbol),
        _ => null,
    };

    /// <summary>
    /// The keyword of the symbol's type, or of the type of a constructor, or null for any other symbol and for a type
    /// without a keyword in the file's version of C#.
    /// </summary>
    private static string? KeywordOf(SemanticModel model, ISymbol? symbol) => symbol switch {
        IMethodSymbol { MethodKind: MethodKind.Constructor } constructor =>
            KeywordOf(model, constructor.ContainingType),
        INamedTypeSymbol type => type.SpecialType switch {
            SpecialType.System_Boolean => "bool",
            SpecialType.System_SByte => "sbyte",
            SpecialType.System_Byte => "byte",
            SpecialType.System_Int16 => "short",
            SpecialType.System_UInt16 => "ushort",
            SpecialType.System_Int32 => "int",
            SpecialType.System_UInt32 => "uint",
            SpecialType.System_Int64 => "long",
            SpecialType.System_UInt64 => "ulong",
            SpecialType.System_Single => "float",
            SpecialType.System_Double => "double",
            SpecialType.System_Decimal => "decimal",
            SpecialType.System_String => "string",
            SpecialType.System_Char => "char",
            SpecialType.System_Object => "object",
            SpecialType.System_Void => "void",
            SpecialType.System_IntPtr when UnifiesNativeIntegers(model) => "nint",
            SpecialType.System_UIntPtr when UnifiesNativeIntegers(model) => "nuint",
            _ => null,
        },
        _ => null,
    };

    /// <summary>
    /// Whether nint and nuint are the same types as IntPtr and UIntPtr: from C# 11 on, on a runtime that says so.
    /// </summary>
    private static bool UnifiesNativeIntegers(SemanticModel model) =>
        ((CSharpParseOptions)model.SyntaxTree.Options).LanguageVersion >= LanguageVersion.CSharp11
        && model.Compilation.SupportsRuntimeCapability(RuntimeCapability.NumericIntPtr);

    /// <summary>
    /// The failure line of a framework type name, and whether the analyzer leaves it alone. A name directly left of a
    /// member access or in a cref is judged by the member-access setting, and any other by the declaration setting,
    /// except a member access, which only the member-access setting judges.
    /// </summary>
    private static Verdict JudgeName(SemanticModel model, SyntaxNode node, string keyword) {
        bool inMemberAccess = node.Parent is MemberAccessExpressionSyntax
            || node.AncestorsAndSelf(ascendOutOfTrivia: false).OfType<XmlCrefAttributeSyntax>().Any();
        string key = inMemberAccess ? _memberAccessKey : _declarationKey;
        bool passes = InsideNameOf(model, node) || node switch {
            QualifiedCrefSyntax => false,
            MemberAccessExpressionSyntax access => !inMemberAccess || HasAlias(model, access, keyword),
            _ => Untouched(model, (NameSyntax)node, keyword),
        };
        return ($"{Lines.Location(node)}: {node} names the type {keyword}, which {key} = {_keywordValue} writes as "
            + "the keyword", passes);
    }

    /// <summary>
    /// Whether the analyzer leaves a framework name written as a name alone: it is on the left of a qualified name, it
    /// is or has a using alias, it is in a using directive, or the keyword would clash with a local or end a cast.
    /// </summary>
    private static bool Untouched(SemanticModel model, NameSyntax name, string keyword) =>
        name.Parent is QualifiedNameSyntax
        || name is IdentifierNameSyntax identifier && model.GetAliasInfo(identifier) != null
        || name is IdentifierNameSyntax && HasAlias(model, name, keyword)
        || name.Parent is UsingDirectiveSyntax directive && (!IsNativeInteger(keyword) || directive.Alias == null)
        || IsNativeInteger(keyword) && (ClashesWithLocal(model, name, keyword) || EndsCast(name, keyword));

    /// <summary>
    /// Whether the analyzer offers a using alias in scope for the type that a name alone or a member access names,
    /// which it offers in place of the keyword.
    /// </summary>
    private static bool HasAlias(SemanticModel model, ExpressionSyntax name, string keyword) =>
        model.LookupNamespacesAndTypes(name.SpanStart).OfType<IAliasSymbol>()
            .Any(alias => KeywordOf(model, alias.Target) == keyword);

    /// <summary>
    /// Whether the keyword is nint or nuint, the keywords that C# writes as names.
    /// </summary>
    private static bool IsNativeInteger(string keyword) => SyntaxFacts.GetKeywordKind(keyword) == SyntaxKind.None;

    /// <summary>
    /// Whether a local of the keyword's name is in scope at a name outside a type context, where the keyword would
    /// mean the local.
    /// </summary>
    private static bool ClashesWithLocal(SemanticModel model, NameSyntax name, string keyword) =>
        !SyntaxFacts.IsInNamespaceOrTypeContext(name)
        && model.LookupSymbols(name.SpanStart, name: keyword).Any(static symbol => symbol is ILocalSymbol);

    /// <summary>
    /// Whether the name is the type of a cast that would no longer parse as a cast with the keyword in its place.
    /// </summary>
    private static bool EndsCast(NameSyntax name, string keyword) =>
        name.Parent is CastExpressionSyntax cast && cast.Type == name
        && !SyntaxFactory.ParseExpression(cast.ReplaceNode(name, SyntaxFactory.IdentifierName(keyword)).ToString())
            .IsKind(SyntaxKind.CastExpression);

    /// <summary>
    /// Whether the node is inside nameof, as the analyzer finds it: an enclosing call of nameof with a constant value.
    /// </summary>
    private static bool InsideNameOf(SemanticModel model, SyntaxNode node) => node.Ancestors()
        .OfType<InvocationExpressionSyntax>()
        .Any(call => call.Expression is IdentifierNameSyntax { Identifier.Text: _nameOf }
            && model.GetConstantValue(call).HasValue);

    /// <summary>
    /// Whether the expression is the name on the right of a dot, an arrow or ::, or the member of a qualified cref.
    /// </summary>
    private static bool IsRightSide(ExpressionSyntax expression) => expression.Parent switch {
        MemberAccessExpressionSyntax access => access.Name == expression,
        MemberBindingExpressionSyntax binding => binding.Name == expression,
        QualifiedNameSyntax qualified => qualified.Right == expression,
        AliasQualifiedNameSyntax aliased => aliased.Name == expression,
        NameMemberCrefSyntax member => member.Parent is QualifiedCrefSyntax cref && cref.Member == member,
        _ => false,
    };
}