import type { Rule } from "eslint";
import ts from "typescript";
import { ProgramListener, ReportAt, VisitAll } from "./TypedRules.ts";

/** The number of lines above which the rule asks to split a function, whose target length is about 50 lines. */
const _reportedAbove = 60;

/** The message at a function that is too long. */
const _message = "Split this function into functions of about 50 lines.";

/** The number of lines from the declaration of the node through its closing line, with empty lines and comments. */
function LineCount(node: ts.Node, file: ts.SourceFile): number {
    const first = file.getLineAndCharacterOfPosition(node.getStart(file)).line;
    return file.getLineAndCharacterOfPosition(node.getEnd()).line - first + 1;
}

/**
 * Creates the rule that fails a function of any kind that is too long. It stands in for max-lines-per-function of
 * ESLint, whose message gives the limit in place of the target.
 */
export function CreateMethodLengthRule(): Rule.RuleModule {
    return {
        meta: { type: "suggestion", schema: [] },

        /** Reports each function of the file that is too long. */
        create(context) {
            return ProgramListener(context, file => {
                VisitAll(file, node => {
                    if (ts.isFunctionLike(node) && LineCount(node, file) > _reportedAbove) {
                        ReportAt(context, node, _message);
                    }
                });
            });
        },
    };
}