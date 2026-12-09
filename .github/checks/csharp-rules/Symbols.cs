using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// What the compiler resolved a node to, as the compilation rules read it.
/// </summary>
internal static class Symbols {
    /// <summary>
    /// The symbol that the compiler picked, or its first candidate when it could not pick one.
    /// </summary>
    public static ISymbol? Resolved(SymbolInfo info) => info.Symbol ?? info.CandidateSymbols.FirstOrDefault();

    /// <summary>
    /// The type and the converted type of an expression.
    /// </summary>
    public static IEnumerable<ITypeSymbol?> Types(SemanticModel model, ExpressionSyntax expression) {
        TypeInfo type = model.GetTypeInfo(expression);
        return [type.Type, type.ConvertedType];
    }
}