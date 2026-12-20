import type { Rule } from "eslint";
import ts from "typescript";
import { ProgramOf, ReportAt, SourceFileOf, VisitAll } from "./TypedRules.ts";

/** Reports each catch clause whose block holds nothing but comments and empty statements. */
function CheckCatches(context: Rule.RuleContext): void {
    const program = ProgramOf(context);
    VisitAll(SourceFileOf(context, program), node => {
        if (ts.isCatchClause(node) && node.block.statements.every(ts.isEmptyStatement)) {
            ReportAt(context, node, "A catch must hold a statement that handles the error or throws it again.");
        }
    });
}

/** Creates the rule that fails on a catch that holds only comments or empty statements. */
export function CreateEmptyCatchRule(): Rule.RuleModule {
    return {
        meta: { type: "problem", schema: [] },
        create: context => ({
            Program: () => {
                CheckCatches(context);
            },
        }),
    };
}