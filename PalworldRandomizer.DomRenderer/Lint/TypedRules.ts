import type { ParserServicesWithTypeInformation, TSESTree } from "@typescript-eslint/utils";
import type { Rule } from "eslint";
import ts from "typescript";
import type { ReportFilter } from "./ReportFilter.ts";

/** A check of one file, with its syntax tree and the TypeScript program that typescript-eslint built for it. */
type ProgramCheck = (file: ts.SourceFile, program: ts.Program) => void;

/** Whether the parser services are those of typescript-eslint with a TypeScript program. */
function HasProgram(services: unknown): services is ParserServicesWithTypeInformation {
    return typeof services === "object" && services !== null && "esTreeNodeToTSNodeMap" in services
        && "program" in services && typeof services.program === "object" && services.program !== null;
}

/** The parser services of typescript-eslint for the file that the rule checks, which hold its TypeScript program. */
function ServicesOf(context: Rule.RuleContext): ParserServicesWithTypeInformation {
    const services: unknown = context.sourceCode.parserServices;

    if (!HasProgram(services)) {
        throw new Error(`The parser gave ${context.id} no TypeScript program for ${context.physicalFilename}`);
    }

    return services;
}

/** Whether the node is one of the syntax tree of typescript-eslint with a node of the TypeScript syntax tree. */
function HasTsNode(node: unknown, services: ParserServicesWithTypeInformation): node is TSESTree.Node {
    return services.esTreeNodeToTSNodeMap.has(node);
}

/** The listener that runs the check on the file that the rule checks, once, at the root of its syntax tree. */
export function ProgramListener(context: Rule.RuleContext, check: ProgramCheck): Rule.RuleListener {
    return {
        /** Runs the check on the file. */
        Program() {
            const program = ServicesOf(context).program;
            const file = program.getSourceFile(context.physicalFilename);

            if (file === undefined) {
                throw new Error(`The TypeScript program of ${context.id} does not hold ${context.physicalFilename}`);
            }

            check(file, program);
        },
    };
}

/**
 * The filter of reports that keeps each report at a location and each report at a node whose node of the TypeScript
 * syntax tree passes the check.
 */
export function KeepAtTsNode(context: Rule.RuleContext,
    keep: (node: ts.Node, program: ts.Program) => boolean): ReportFilter {
    return descriptor => {
        const node: unknown = "node" in descriptor ? descriptor.node : null;
        const services = ServicesOf(context);
        return !HasTsNode(node, services) || keep(services.esTreeNodeToTSNodeMap.get(node), services.program);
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