import type { Rule } from "eslint";
import ts from "typescript";

/** Whether the value is a program of the TypeScript compiler, as the parser services of typescript-eslint hold it. */
function IsProgram(value: unknown): value is ts.Program {
    return typeof value === "object" && value !== null && "getTypeChecker" in value;
}

/** The TypeScript program that typescript-eslint built for the file that the rule checks. */
export function ProgramOf(context: Rule.RuleContext): ts.Program {
    const services: unknown = context.sourceCode.parserServices;

    if (typeof services === "object" && services !== null && "program" in services && IsProgram(services.program)) {
        return services.program;
    }

    throw new Error(`${context.id} needs type information, which the parser gave ${context.physicalFilename} none of`);
}

/** The source file of the program for the file that the rule checks. */
export function SourceFileOf(context: Rule.RuleContext, program: ts.Program): ts.SourceFile {
    const sourceFile = program.getSourceFile(context.physicalFilename);

    if (sourceFile === undefined) {
        throw new Error(`The TypeScript program of ${context.id} does not hold ${context.physicalFilename}`);
    }

    return sourceFile;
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

/** Whether the node declares something that exists outside the program: in a declaration file or a declare block. */
export function IsAmbient(node: ts.Node): boolean {
    return node.getSourceFile().isDeclarationFile || InDeclareBlock(node);
}

/** Whether the node carries the modifier declare or sits inside a node that does. */
export function InDeclareBlock(node: ts.Node): boolean {
    return ts.findAncestor(node, HasDeclareKeyword) !== undefined;
}

/** Whether the node carries the modifier declare. */
function HasDeclareKeyword(node: ts.Node): boolean {
    return ts.canHaveModifiers(node)
        && (ts.getModifiers(node) ?? []).some(modifier => modifier.kind === ts.SyntaxKind.DeclareKeyword);
}