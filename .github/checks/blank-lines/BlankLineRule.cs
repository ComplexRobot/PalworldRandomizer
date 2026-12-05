using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

/// <summary>
/// The rule that a statement opening a scoped block has an empty line before it. Shared by the
/// Blank lines before blocks check and the tool that inserted the lines, so the two cannot disagree.
/// </summary>
public static class BlankLineRule {
    /// <summary>
    /// One statement that opens a scoped block: its keyword, the 0-based line of its first token,
    /// the 0-based line the empty line belongs above (the first of the comment and preprocessor
    /// lines directly above the statement, or the statement's own line), and whether that empty
    /// line is required and missing.
    /// </summary>
    public record Finding(string Kind, int Line, int Top, bool Missing);

    /// <summary>
    /// Returns every if, for, foreach, while, do, switch, try, using with a body, lock, fixed,
    /// checked, unchecked and bare block statement of <paramref name="tree"/>. No empty line is
    /// required for one that is the first statement of its block or switch section (so also one
    /// directly after a case or default label), the if of an else if, one that is the body of
    /// another statement without braces, one that does not start its line, or one with only
    /// comment and preprocessor lines above it in the file. <paramref name="lines"/> are the lines
    /// of the tree's text without their line endings.
    /// </summary>
    public static List<Finding> Find(SyntaxTree tree, IReadOnlyList<string> lines) {
        List<Finding> findings = [];

        foreach (StatementSyntax statement in tree.GetRoot().DescendantNodes().OfType<StatementSyntax>()) {
            string? kind = Kind(statement);

            if (kind == null) {
                continue;
            }

            SyntaxToken first = statement.GetFirstToken();
            int line = tree.GetLineSpan(first.Span).StartLinePosition.Line;
            int top = line;

            while (top > 0 && IsCommentOrDirective(lines[top - 1])) {
                top--;
            }

            bool required = !IsFirst(statement)
                && lines[line].Length - lines[line].TrimStart().Length
                    == tree.GetLineSpan(first.Span).StartLinePosition.Character
                && top > 0;
            findings.Add(new Finding(kind, line, top, required && lines[top - 1].Trim().Length > 0));
        }

        return findings;
    }

    /// <summary>
    /// Returns the keyword of a statement that opens a scoped block, "block" for a bare block
    /// statement, or null for any other statement.
    /// </summary>
    static string? Kind(StatementSyntax statement) => statement switch {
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
    /// True when the statement needs no empty line for its position: it is the first statement of
    /// its block or switch section, the first top-level statement, or not directly inside a block,
    /// switch section or the top level (the if of an else if, or the body of another statement).
    /// </summary>
    static bool IsFirst(StatementSyntax statement) => statement.Parent switch {
        BlockSyntax block => block.Statements[0] == statement,
        SwitchSectionSyntax section => section.Statements[0] == statement,
        GlobalStatementSyntax global => global.Parent is CompilationUnitSyntax unit
            && unit.Members.OfType<GlobalStatementSyntax>().First() == global,
        _ => true,
    };

    /// <summary>True when the line holds only a comment or a preprocessor directive.</summary>
    static bool IsCommentOrDirective(string line) {
        string text = line.Trim();
        return text.StartsWith("//") || text.StartsWith("/*") || text.StartsWith("*") || text.StartsWith("#");
    }
}
