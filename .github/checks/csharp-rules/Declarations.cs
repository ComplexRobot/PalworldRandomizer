using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The names that C# declarations introduce: the parts of a namespace name, types, methods, local functions,
/// properties, events, enum members, fields, locals, parameters, type parameters, foreach, catch, out, pattern and
/// deconstruction variables, tuple element names in a tuple type and in a tuple literal, the members of an anonymous
/// type, labels, query range variables and using aliases.
/// </summary>
internal static class Declarations {
    /// <summary>
    /// The kind of a declared type or delegate.
    /// </summary>
    private const string _declaredType = "type";

    /// <summary>
    /// The kind of a variable that a query clause declares.
    /// </summary>
    private const string _rangeVariable = "range variable";

    /// <summary>
    /// The kind of a named element of a tuple type or a tuple literal.
    /// </summary>
    private const string _tupleElement = "tuple element";

    /// <summary>
    /// Each node of the tree that declares a name, with the name and the line that a rule reports for it.
    /// </summary>
    public static IEnumerable<(SyntaxNode Node, string Name, string Line)> All(SyntaxTree tree) =>
        tree.GetRoot().DescendantNodes()
            .Select(node => (Node: node, Declared: Declared(node)))
            .Where(item => item.Declared.Name.ValueText.Length > 0)
            .Select(item => (item.Node, item.Declared.Name.ValueText, NameLine(tree, item.Declared)));

    /// <summary>
    /// The file and line of the name, its kind and its text.
    /// </summary>
    private static string NameLine(SyntaxTree tree, (SyntaxToken Name, string Kind) declared) =>
        $"{Lines.Location(tree, declared.Name.Span)}: {declared.Kind} {declared.Name.ValueText}";

    /// <summary>
    /// The name the node declares and its kind. A node that declares no name gives an empty name.
    /// </summary>
    public static (SyntaxToken Name, string Kind) Declared(SyntaxNode node) => node switch {
        InterfaceDeclarationSyntax item => (item.Identifier, "interface"),
        BaseTypeDeclarationSyntax item => (item.Identifier, _declaredType),
        DelegateDeclarationSyntax item => (item.Identifier, _declaredType),
        MethodDeclarationSyntax item => (item.Identifier, DeclarationKinds.Method),
        LocalFunctionStatementSyntax item => (item.Identifier, DeclarationKinds.LocalFunction),
        PropertyDeclarationSyntax item => (item.Identifier, DeclarationKinds.Property),
        EventDeclarationSyntax item => (item.Identifier, DeclarationKinds.Event),
        EnumMemberDeclarationSyntax item => (item.Identifier, DeclarationKinds.EnumMember),
        VariableDeclaratorSyntax item => (item.Identifier, "variable"),
        ParameterSyntax item => (item.Identifier, "parameter"),
        TypeParameterSyntax item => (item.Identifier, "type parameter"),
        SingleVariableDesignationSyntax item => (item.Identifier, DesignationKind(item)),
        ForEachStatementSyntax item => (item.Identifier, "foreach variable"),
        CatchDeclarationSyntax item => (item.Identifier, "catch variable"),
        LabeledStatementSyntax item => (item.Identifier, "label"),
        FromClauseSyntax item => (item.Identifier, _rangeVariable),
        LetClauseSyntax item => (item.Identifier, _rangeVariable),
        JoinClauseSyntax item => (item.Identifier, _rangeVariable),
        JoinIntoClauseSyntax item => (item.Identifier, _rangeVariable),
        QueryContinuationSyntax item => (item.Identifier, _rangeVariable),
        TupleElementSyntax item => (item.Identifier, _tupleElement),
        UsingDirectiveSyntax { Alias: not null } item => (item.Alias.Name.Identifier, "alias"),
        AnonymousObjectMemberDeclaratorSyntax { NameEquals: not null } item =>
            (item.NameEquals.Name.Identifier, "anonymous type member"),
        ArgumentSyntax { NameColon: not null, Parent: TupleExpressionSyntax } item =>
            (item.NameColon.Name.Identifier, _tupleElement),
        IdentifierNameSyntax item when item.Ancestors().SkipWhile(parent => parent is NameSyntax).FirstOrDefault()
            is BaseNamespaceDeclarationSyntax => (item.Identifier, "namespace"),
        _ => (default, ""),
    };

    /// <summary>
    /// The node that holds the designation, outside any parenthesized designation around it.
    /// </summary>
    public static SyntaxNode? DesignationOwner(SyntaxNode designation) =>
        designation.Ancestors().SkipWhile(parent => parent is ParenthesizedVariableDesignationSyntax).FirstOrDefault();

    /// <summary>
    /// The kind of a variable that a designation declares: an out variable, a pattern variable or a deconstruction
    /// variable.
    /// </summary>
    private static string DesignationKind(SingleVariableDesignationSyntax designation) =>
        DesignationOwner(designation) switch {
            PatternSyntax => "pattern variable",
            DeclarationExpressionSyntax { Parent: ArgumentSyntax argument }
                when argument.RefKindKeyword.IsKind(SyntaxKind.OutKeyword) => "out variable",
            _ => "deconstruction variable",
        };
}