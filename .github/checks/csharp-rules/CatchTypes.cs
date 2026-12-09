using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule catch-types. A catch clause fails when it has no type, when its type resolves to System.Exception, a when
/// filter or an alias notwithstanding, or when its block is empty: every statement inside the block, at any depth, is
/// an empty statement or a block.
/// </summary>
internal static class CatchTypes {
    /// <summary>
    /// The metadata name of the type that a catch clause must not catch.
    /// </summary>
    private const string ExceptionType = "System.Exception";

    /// <summary>
    /// Yields each catch clause of the tracked files, with its file, line and problems, and whether it has none.
    /// </summary>
    public static IEnumerable<(string Location, bool Ok)> Check(Projects projects) => projects.TrackedTrees()
        .SelectMany(file => file.Tree.GetRoot().DescendantNodes().OfType<CatchClauseSyntax>()
            .Select(clause => Judge(file.Model, clause)));

    /// <summary>
    /// The failure line of a catch clause, which names its problems, and whether it has none.
    /// </summary>
    private static (string Location, bool Ok) Judge(SemanticModel model, CatchClauseSyntax clause) {
        List<string> problems = Problems(model, clause).ToList();
        return ($"{Lines.Location(clause)}: catch clause that {string.Join(" and ", problems)}", problems.Count == 0);
    }

    /// <summary>
    /// What is wrong with a catch clause: it has no type, it catches System.Exception, its block is empty.
    /// </summary>
    private static IEnumerable<string> Problems(SemanticModel model, CatchClauseSyntax clause) {
        ITypeSymbol? caught = clause.Declaration == null ? null : model.GetTypeInfo(clause.Declaration.Type).Type;
        INamedTypeSymbol? exception = model.Compilation.GetTypeByMetadataName(ExceptionType);
        (bool Fails, string Problem)[] checks = [
            (clause.Declaration == null, "has no type"),
            (caught != null && SymbolEqualityComparer.Default.Equals(caught, exception), $"catches {ExceptionType}"),
            (IsEmpty(clause.Block), "has an empty block"),
        ];
        return checks.Where(check => check.Fails).Select(check => check.Problem);
    }

    /// <summary>
    /// True when every statement inside the block, at any depth, is an empty statement or a block.
    /// </summary>
    private static bool IsEmpty(BlockSyntax block) => block.DescendantNodes()
        .OfType<StatementSyntax>()
        .All(statement => statement is EmptyStatementSyntax or BlockSyntax);
}