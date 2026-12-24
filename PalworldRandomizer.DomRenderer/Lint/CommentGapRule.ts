import type { AST, Rule, SourceCode } from "eslint";

/** A comment of a file. */
type SourceComment = ReturnType<SourceCode["getAllComments"]>[number];

/** The message at a comment above an empty line. */
const _message = "Put the comment right above what it is about, without an empty line between them.";

/** The number of lines from the end of the first part of a file to the start of the second, or null without both. */
function LinesBetween(first: AST.Token | SourceComment | null,
    second: AST.Token | SourceComment | null): number | null {
    return first?.loc && second?.loc ? second.loc.start.line - first.loc.end.line : null;
}

/** Whether an empty line follows the comment, which does not stand behind code on its line, and more follows that. */
function HasGap(sourceCode: SourceCode, comment: SourceComment): boolean {
    const before = sourceCode.getTokenBefore(comment, { includeComments: true });
    const after = sourceCode.getTokenAfter(comment, { includeComments: true });
    return LinesBetween(before, comment) !== 0 && (LinesBetween(comment, after) ?? 0) > 1;
}

/** Creates the rule that fails an empty line between a comment and what follows it. */
export function CreateCommentGapRule(): Rule.RuleModule {
    return {
        meta: { type: "layout", schema: [] },

        /** Reports each comment above an empty line at the root of the syntax tree. */
        create(context) {
            return {
                /** Reports each comment of the file above an empty line. */
                Program() {
                    context.sourceCode.getAllComments().filter(comment => HasGap(context.sourceCode, comment))
                        .forEach(comment => {
                            context.report({ node: comment, message: _message });
                        });
                },
            };
        },
    };
}