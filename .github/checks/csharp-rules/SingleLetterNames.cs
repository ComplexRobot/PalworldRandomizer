using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule single-letter-names. No declared name is one character long, except _, the counter of a for statement, a
/// lambda parameter, a variable declared by a pattern and a type parameter. Judged are the parts of a namespace name,
/// types, methods, local functions, properties, events, enum members, fields, locals, parameters, foreach, catch,
/// out and deconstruction variables, tuple element names in a tuple type and in a tuple literal, the members of an
/// anonymous type, labels, query range variables and using aliases. A parameter of an anonymous method is no lambda
/// parameter.
/// </summary>
internal static class SingleLetterNames {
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
    /// Yields each declared name of the tree, with its file, line, kind and text, and whether it is longer than one
    /// character, is _ or is exempt.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .Select(Declared)
        .Where(declared => declared.Name.ValueText.Length > 0)
        .Select(declared => (
            $"{Lines.Location(tree, declared.Name.Span)}: {declared.Kind} {declared.Name.ValueText}",
            declared.Exempt || declared.Name.ValueText.Length != 1 || declared.Name.ValueText == "_"));

    /// <summary>
    /// The name the node declares, its kind and whether the rule exempts it. A node that declares no name gives an
    /// empty name.
    /// </summary>
    private static (SyntaxToken Name, string Kind, bool Exempt) Declared(SyntaxNode node) => node switch {
        BaseTypeDeclarationSyntax item => (item.Identifier, _declaredType, false),
        DelegateDeclarationSyntax item => (item.Identifier, _declaredType, false),
        MethodDeclarationSyntax item => (item.Identifier, DeclarationKinds.Method, false),
        LocalFunctionStatementSyntax item => (item.Identifier, DeclarationKinds.LocalFunction, false),
        PropertyDeclarationSyntax item => (item.Identifier, DeclarationKinds.Property, false),
        EventDeclarationSyntax item => (item.Identifier, DeclarationKinds.Event, false),
        EnumMemberDeclarationSyntax item => (item.Identifier, DeclarationKinds.EnumMember, false),
        VariableDeclaratorSyntax item => (item.Identifier, "variable", item.Parent?.Parent is ForStatementSyntax),
        ParameterSyntax item => (item.Identifier, "parameter",
            item.Parent is SimpleLambdaExpressionSyntax || item.Parent?.Parent is ParenthesizedLambdaExpressionSyntax),
        TypeParameterSyntax item => (item.Identifier, "type parameter", true),
        SingleVariableDesignationSyntax item => (item.Identifier, DesignationKind(item),
            DesignationOwner(item) is PatternSyntax),
        ForEachStatementSyntax item => (item.Identifier, "foreach variable", false),
        CatchDeclarationSyntax item => (item.Identifier, "catch variable", false),
        LabeledStatementSyntax item => (item.Identifier, "label", false),
        FromClauseSyntax item => (item.Identifier, _rangeVariable, false),
        LetClauseSyntax item => (item.Identifier, _rangeVariable, false),
        JoinClauseSyntax item => (item.Identifier, _rangeVariable, false),
        JoinIntoClauseSyntax item => (item.Identifier, _rangeVariable, false),
        QueryContinuationSyntax item => (item.Identifier, _rangeVariable, false),
        TupleElementSyntax item => (item.Identifier, _tupleElement, false),
        UsingDirectiveSyntax { Alias: not null } item => (item.Alias.Name.Identifier, "alias", false),
        AnonymousObjectMemberDeclaratorSyntax { NameEquals: not null } item =>
            (item.NameEquals.Name.Identifier, "anonymous type member", false),
        ArgumentSyntax { NameColon: not null, Parent: TupleExpressionSyntax } item =>
            (item.NameColon.Name.Identifier, _tupleElement, false),
        IdentifierNameSyntax item when item.Ancestors().SkipWhile(parent => parent is NameSyntax).FirstOrDefault()
            is BaseNamespaceDeclarationSyntax => (item.Identifier, "namespace", false),
        _ => (default, "", true),
    };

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

    /// <summary>
    /// The node that holds the designation, outside any parenthesized designation around it.
    /// </summary>
    private static SyntaxNode? DesignationOwner(SyntaxNode designation) =>
        designation.Ancestors().SkipWhile(parent => parent is ParenthesizedVariableDesignationSyntax).FirstOrDefault();
}