using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule nesting. No statement is deeper than three levels. A statement written directly in the body of a method,
/// constructor, accessor or local function or in the top-level statements is at level 0. The body of if and of its
/// else, each section of a switch statement, the body of for, foreach, while and do, the try, catch and finally blocks
/// and the body of a using statement and of lock each add one level. The if of an else if sits at the level of the
/// first if of its chain. A statement inside a lambda or local function continues from the level where the lambda or
/// local function is written.
/// </summary>
internal static class Nesting {
    /// <summary>
    /// The deepest level a statement may have.
    /// </summary>
    private const int MaximumLevel = 3;

    /// <summary>
    /// Yields each statement of the tree that is not a block, with its file, line and level, and whether its level is
    /// three at most.
    /// </summary>
    public static IEnumerable<(string Location, bool Ok)> Check(SyntaxTree tree) => tree.GetRoot().DescendantNodes()
        .OfType<StatementSyntax>()
        .Where(statement => statement is not BlockSyntax)
        .Select(statement => (Statement: statement, Level: Level(ChainStart(statement))))
        .Select(item => ($"{Lines.Location(item.Statement)}: level {item.Level}", item.Level <= MaximumLevel));

    /// <summary>
    /// The first if of the chain when the statement is the if of an else if, otherwise the statement itself.
    /// </summary>
    private static SyntaxNode ChainStart(SyntaxNode statement) =>
        statement is IfStatementSyntax { Parent: ElseClauseSyntax { Parent: IfStatementSyntax outer } }
            ? ChainStart(outer)
            : statement;

    /// <summary>
    /// The number of ancestors on the way from the node up to the root whose part that holds the way adds a level.
    /// </summary>
    private static int Level(SyntaxNode node) => node.AncestorsAndSelf()
        .Zip(node.Ancestors())
        .Count(step => AddsLevel(step.Second, step.First));

    /// <summary>
    /// True when the child of the ancestor is a part that puts its statements one level down.
    /// </summary>
    private static bool AddsLevel(SyntaxNode ancestor, SyntaxNode child) => ancestor switch {
        IfStatementSyntax item =>
            (child == item.Statement || child == item.Else) && item.Parent is not ElseClauseSyntax,
        SwitchStatementSyntax => child is SwitchSectionSyntax,
        ForStatementSyntax item => child == item.Statement,
        CommonForEachStatementSyntax item => child == item.Statement,
        WhileStatementSyntax item => child == item.Statement,
        DoStatementSyntax item => child == item.Statement,
        TryStatementSyntax item => child == item.Block,
        CatchClauseSyntax item => child == item.Block,
        FinallyClauseSyntax => true,
        UsingStatementSyntax item => child == item.Statement,
        LockStatementSyntax item => child == item.Statement,
        _ => false,
    };
}