import {
    ESLintUtils, type ParserServicesWithTypeInformation, type TSESLint, type TSESTree,
} from "@typescript-eslint/utils";
import type { Rule } from "eslint";
import ts from "typescript";

/** A check of one file, with the TypeScript program that typescript-eslint built for it and the file's syntax tree. */
type ProgramCheck = (program: ts.Program, file: ts.SourceFile) => void;

/** The parser services of typescript-eslint for the file that the rule checks, which hold its TypeScript program. */
function ServicesOf(context: Rule.RuleContext): ParserServicesWithTypeInformation {
    return ESLintUtils.getParserServices(context as unknown as Readonly<TSESLint.RuleContext<string, unknown[]>>);
}

/** The listener that runs the check on the file that the rule checks, once, at the root of its syntax tree. */
export function ProgramListener(context: Rule.RuleContext, check: ProgramCheck): Rule.RuleListener {
    return {
        Program: () => {
            const program = ServicesOf(context).program;
            const file = program.getSourceFile(context.physicalFilename);

            if (file === undefined) {
                throw new Error(`The TypeScript program of ${context.id} does not hold ${context.physicalFilename}`);
            }

            check(program, file);
        },
    };
}

/**
 * The filter of reports that keeps each report at a location and each report at a node whose node of the TypeScript
 * syntax tree passes the check.
 */
export function KeepAtTsNode(context: Rule.RuleContext,
    keep: (node: ts.Node, program: ts.Program) => boolean): (descriptor: Rule.ReportDescriptor) => boolean {
    return descriptor => {
        if (!("node" in descriptor)) {
            return true;
        }

        const services = ServicesOf(context);
        const node = services.esTreeNodeToTSNodeMap.get(descriptor.node as unknown as TSESTree.Node);
        return keep(node, services.program);
    };
}

/** Reports the message at the node of the TypeScript syntax tree of the file that the rule checks. */
export function ReportAt(context: Rule.RuleContext, node: ts.Node, message: string): void {
    const sourceCode = context.sourceCode;
    context.report({
        loc: {
            start: sourceCode.getLocFromIndex(node.getStart(node.getSourceFile())),
            end: sourceCode.getLocFromIndex(node.getEnd()),
        },
        message,
    });
}

/** Calls the visitor on the node and on each node below it. */
export function VisitAll(node: ts.Node, visit: (node: ts.Node) => void): void {
    visit(node);
    ts.forEachChild(node, child => {
        VisitAll(child, visit);
    });
}

/** Whether the node carries the modifier of the kind given, such as declare, private or static. */
export function HasModifier(node: ts.Node, kind: ts.ModifierSyntaxKind): boolean {
    return ts.canHaveModifiers(node) && (ts.getModifiers(node) ?? []).some(modifier => modifier.kind === kind);
}

/** Whether the node declares something that exists outside the program: in a declaration file or a declare block. */
export function IsAmbient(node: ts.Node): boolean {
    return node.getSourceFile().isDeclarationFile || InDeclareBlock(node);
}

/** Whether the node carries the modifier declare or sits inside a node that does. */
export function InDeclareBlock(node: ts.Node): boolean {
    return ts.findAncestor(node, ancestor => HasModifier(ancestor, ts.SyntaxKind.DeclareKeyword)) !== undefined;
}