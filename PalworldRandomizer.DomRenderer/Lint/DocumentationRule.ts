import type { Rule } from "eslint";
import ts from "typescript";
import { ProgramOf, ReportAt, SourceFileOf, VisitAll } from "./TypedRules.ts";

/** Whether the node is a declaration that the standards give a documentation comment with a summary. */
function NeedsDocumentation(node: ts.Node): boolean {
    if (ts.isClassDeclaration(node) || ts.isInterfaceDeclaration(node) || ts.isTypeAliasDeclaration(node)) {
        return true;
    }

    if (ts.isFunctionDeclaration(node)) {
        return node.name !== undefined;
    }

    return (ts.isClassElement(node) && !ts.isClassStaticBlockDeclaration(node) && !ts.isSemicolonClassElement(node))
        || (ts.isTypeElement(node) && ts.isInterfaceDeclaration(node.parent));
}

/** The summary of the documentation comment right before the node, or an empty text when it has none. */
function SummaryOf(node: ts.Node, text: string): string {
    const comment = ts.getLeadingCommentRanges(text, node.pos)?.at(-1);

    if (comment?.kind !== ts.SyntaxKind.MultiLineCommentTrivia || !text.startsWith("/**", comment.pos)) {
        return "";
    }

    const lines = text.slice(comment.pos + 3, comment.end - 2).split("\n");
    const first = lines.map(line => line.replace(/^\s*\*?/, "").trim()).find(line => line !== "") ?? "";
    return first.startsWith("@") ? "" : first;
}

/** Reports each class, interface, type alias, named function and member that has no documentation summary. */
function CheckDocumentation(context: Rule.RuleContext): void {
    const program = ProgramOf(context);
    const file = SourceFileOf(context, program);
    VisitAll(file, node => {
        if (NeedsDocumentation(node) && SummaryOf(node, file.text) === "") {
            const name = ts.getNameOfDeclaration(node as ts.Declaration);
            ReportAt(context, name ?? node, "Give the declaration a documentation comment that starts with a summary.");
        }
    });
}

/** Creates the rule that fails on a class, interface, type alias, named function or member without a summary. */
export function CreateDocumentationRule(): Rule.RuleModule {
    return {
        meta: { type: "problem", schema: [] },
        create: context => ({
            Program: () => {
                CheckDocumentation(context);
            },
        }),
    };
}