using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Text;

/// <summary>
/// The rule blank-lines. Every if, for, foreach, while, do, switch, try, using with a body, lock, fixed, checked,
/// unchecked and bare block statement has an empty line before it, or before the // comment and # directive lines
/// directly above it. None is needed for the first statement of a block or switch section, the if of an else if, the
/// body of another statement without braces, a statement that does not start its line, or one with only such lines
/// above it in the file. No such statement that starts its line has an empty line between it and a // comment above.
/// </summary>
internal static class BlankLines {
    /// <summary>
    /// Yields each statement of the tree that opens a scoped block, with its file, line and keyword, and whether the
    /// empty lines above it are right.
    /// </summary>
    public static IEnumerable<Verdict> Check(SyntaxTree tree) {
        string[] lines = [.. tree.GetText().Lines.Select(line => line.ToString().Trim())];
        return tree.GetRoot().DescendantNodes().OfType<StatementSyntax>()
            .Select(statement => (Statement: statement, Kind: BlockKind(statement)))
            .Where(item => item.Kind != null)
            .Select(item => ($"{Lines.Location(item.Statement)}: {item.Kind}",
                !StartsLine(item.Statement) || IsSpaced(item.Statement, lines)));
    }

    /// <summary>
    /// Whether nothing but white space stands before the statement on its line.
    /// </summary>
    private static bool StartsLine(StatementSyntax statement) {
        TextLine line = statement.SyntaxTree.GetText().Lines.GetLineFromPosition(statement.SpanStart);
        return string.IsNullOrWhiteSpace(line.ToString()[..(statement.SpanStart - line.Start)]);
    }

    /// <summary>
    /// Whether the statement, which starts its line, has the empty line it needs above it and none below its comment.
    /// </summary>
    /// <param name="statement">The statement.</param>
    /// <param name="lines">The lines of its file without the white space around them.</param>
    private static bool IsSpaced(StatementSyntax statement, IReadOnlyList<string> lines) {
        string[] above = [.. lines.Take(Lines.Line(statement.SyntaxTree, statement.Span) - 1).Reverse()];
        string[] unattached = [.. above.SkipWhile(line => IsComment(line) || line is ['#', ..])];
        bool hasGap = above is ["", ..] && IsComment(above.FirstOrDefault(line => line.Length > 0, ""));
        return !hasGap && (IsFirst(statement) || unattached is [] or ["", ..]);
    }

    /// <summary>
    /// Whether the line is a // comment.
    /// </summary>
    private static bool IsComment(string line) => line is ['/', '/', ..];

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