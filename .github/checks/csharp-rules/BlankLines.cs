using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule blank-lines. Every if, for, foreach, while, do, switch, try, using with a body, lock, fixed, checked,
/// unchecked and bare block statement has an empty line before it, or before the // comment and # directive lines
/// directly above it. None is needed for the first statement of a block or switch section, the if of an else if, the
/// body of another statement without braces, a statement that does not start its line, or one with only such lines
/// above it in the file.
/// </summary>
internal static class BlankLines {
    /// <summary>
    /// Yields each statement of the tree that opens a scoped block, with its file, line and keyword, and whether it has
    /// the empty line it needs.
    /// </summary>
    public static IEnumerable<(string Location, bool Ok)> Check(SyntaxTree tree) {
        string[] lines = tree.GetText().Lines.Select(line => line.ToString()).ToArray();

        foreach (StatementSyntax statement in tree.GetRoot().DescendantNodes().OfType<StatementSyntax>()) {
            string? kind = BlockKind(statement);

            if (kind == null) {
                continue;
            }

            FileLinePositionSpan start = tree.GetLineSpan(statement.GetFirstToken().Span);
            int line = start.StartLinePosition.Line;
            int top = line;

            while (top > 0 && lines[top - 1].TrimStart() is ['/', '/', ..] or ['#', ..]) {
                top--;
            }

            bool required = !IsFirst(statement)
                && lines[line].Length - lines[line].TrimStart().Length == start.StartLinePosition.Character
                && top > 0;
            yield return ($"{tree.FilePath}({line + 1}): {kind}", !required || lines[top - 1].Trim().Length == 0);
        }
    }

    /// <summary>
    /// The keyword of a statement that opens a scoped block, "block" for a bare block, or null for any other statement.
    /// </summary>
    private static string? BlockKind(StatementSyntax statement) => statement switch {
        IfStatementSyntax => "if",
        ForStatementSyntax => "for",
        CommonForEachStatementSyntax => "foreach",
        WhileStatementSyntax => "while",
        DoStatementSyntax => "do",
        SwitchStatementSyntax => "switch",
        TryStatementSyntax => "try",
        UsingStatementSyntax => "using",
        LockStatementSyntax => "lock",
        FixedStatementSyntax => "fixed",
        CheckedStatementSyntax item => item.Keyword.Text,
        BlockSyntax { Parent: BlockSyntax or SwitchSectionSyntax } => "block",
        _ => null,
    };

    /// <summary>
    /// True when the statement is first in its block, switch section or the top level, or is not directly in one.
    /// </summary>
    private static bool IsFirst(StatementSyntax statement) => statement.Parent switch {
        BlockSyntax block => block.Statements[0] == statement,
        SwitchSectionSyntax section => section.Statements[0] == statement,
        GlobalStatementSyntax global => global.Parent is CompilationUnitSyntax unit
            && unit.Members.OfType<GlobalStatementSyntax>().First() == global,
        _ => true,
    };
}