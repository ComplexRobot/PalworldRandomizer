import type { AST, Rule, SourceCode } from "eslint";

/** A statement of a module, a block or a case, as the syntax tree of ESLint holds it. */
type Statement = AST.Program["body"][number];

/** The kinds of statements that open a block, which a blank line must come before. */
const _blockStatements: ReadonlySet<string> = new Set(["IfStatement", "ForStatement", "ForInStatement",
    "ForOfStatement", "WhileStatement", "DoWhileStatement", "SwitchStatement", "TryStatement", "BlockStatement"]);

/** The first line of the statement with the comments right above it, which stay with it, below the line given. */
function TopLine(sourceCode: SourceCode, statement: Statement, floor: number): number {
    let top = sourceCode.getLoc(statement).start.line;

    for (const comment of sourceCode.getCommentsBefore(statement).toReversed()) {
        const location = sourceCode.getLoc(comment);

        if (location.end.line < top - 1 || location.start.line <= floor) {
            break;
        }

        top = location.start.line;
    }

    return top;
}

/** Reports each statement that opens a block and follows another statement of the list with no blank line between. */
function CheckStatements(context: Rule.RuleContext, statements: readonly Statement[]): void {
    const sourceCode = context.sourceCode;
    statements.forEach((statement, index) => {
        const previous = statements[index - 1];

        if (previous === undefined || !_blockStatements.has(statement.type)) {
            return;
        }

        const end = sourceCode.getLoc(previous).end.line;

        if (!sourceCode.lines.slice(end, TopLine(sourceCode, statement, end) - 1).some(line => line.trim() === "")) {
            context.report({ loc: sourceCode.getLoc(statement), message: "Put a blank line before a statement that "
                + "opens a block, above the comments that belong to it." });
        }
    });
}

/** Creates the rule that fails a statement that opens a block without a blank line before it, but the first one. */
export function CreateBlankLineRule(): Rule.RuleModule {
    return {
        meta: { type: "layout", schema: [] },
        create: context => ({
            Program: node => {
                CheckStatements(context, node.body);
            },
            BlockStatement: node => {
                CheckStatements(context, node.body);
            },
            StaticBlock: node => {
                CheckStatements(context, node.body);
            },
            SwitchCase: node => {
                CheckStatements(context, node.consequent);
            },
        }),
    };
}