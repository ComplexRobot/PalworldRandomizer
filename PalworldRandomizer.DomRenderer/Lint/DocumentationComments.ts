import { readFileSync } from "node:fs";
import * as ts from "typescript";

/** A line and a column of a text, with lines broken at CR LF, CR and LF and columns counted in code points. */
interface ITextPosition {
    /** The line, counted from 1. */
    readonly Line: number;

    /** The column, counted from 0. */
    readonly Column: number;
}

/** A documentation comment that spans more than one line, at the line and column of its opening slash. */
interface IDocumentationComment extends ITextPosition {
    /** The line of the star and slash that close the comment, counted from 1. */
    readonly EndLine: number;
}

/** A syntax error that the parser found in a file. */
interface ISyntaxError {
    /** The line where the error starts, counted from 1. */
    readonly Line: number;

    /** The message of the parser. */
    readonly Message: string;
}

/** What the parser found in one TypeScript file. */
interface IFileComments {
    /** The path of the file as it was given. */
    readonly Path: string;

    /** The documentation comments of the file that span more than one line, none when it has a syntax error. */
    readonly Comments: readonly IDocumentationComment[];

    /** The syntax errors of the file. */
    readonly Errors: readonly ISyntaxError[];
}

/** The line breaks that end a line. */
const _lineBreak = /\r\n|\r|\n/;

/** The text that a documentation comment starts with. */
const _documentationOpener = "/**";

/** The empty block comment, which starts like a documentation comment and is none. */
const _emptyComment = "/**/";

/** The position in the text as a line and a column. */
function Locate(text: string, position: number): ITextPosition {
    const lines = text.slice(0, position).split(_lineBreak);
    return { Line: lines.length, Column: Array.from(lines.at(-1) ?? "").length };
}

/** Calls the visitor for each token below the node, but not for the nodes built of documentation comments. */
function VisitTokens(node: ts.Node, sourceFile: ts.SourceFile, visitor: (token: ts.Node) => void): void {
    if (ts.isTokenKind(node.kind)) {
        visitor(node);
        return;
    }

    for (const child of node.getChildren(sourceFile)) {
        if (!ts.isJSDoc(child)) {
            VisitTokens(child, sourceFile, visitor);
        }
    }
}

/** The comments of the source file: those before each token and those after it on its line. */
function CommentRanges(sourceFile: ts.SourceFile): ts.CommentRange[] {
    const ranges: ts.CommentRange[] = [];
    VisitTokens(sourceFile, sourceFile, token => {
        ranges.push(...ts.getLeadingCommentRanges(sourceFile.text, token.pos) ?? [],
            ...ts.getTrailingCommentRanges(sourceFile.text, token.end) ?? []);
    });
    return ranges;
}

/** Whether the comment range of the text holds a documentation comment. */
function IsDocumentation(text: string, range: ts.CommentRange): boolean {
    const comment = text.slice(range.pos, range.end);
    const isBlock = range.kind === ts.SyntaxKind.MultiLineCommentTrivia;
    return isBlock && comment.startsWith(_documentationOpener) && comment !== _emptyComment;
}

/** The documentation comments of the source file that span more than one line. */
function DocumentationComments(sourceFile: ts.SourceFile): IDocumentationComment[] {
    const text = sourceFile.text;
    return CommentRanges(sourceFile)
        .filter(range => IsDocumentation(text, range))
        .map(range => ({ ...Locate(text, range.pos), EndLine: Locate(text, range.end).Line }))
        .filter(comment => comment.EndLine > comment.Line);
}

/** What the parser found in the file at the path, which the program holds. */
function FileComments(program: ts.Program, path: string): IFileComments {
    const sourceFile = program.getSourceFile(path);

    if (sourceFile === undefined) {
        throw new Error(`TypeScript parsed no source file for ${path}.`);
    }

    const errors = program.getSyntacticDiagnostics(sourceFile).map(diagnostic => ({
        Line: Locate(sourceFile.text, diagnostic.start).Line,
        Message: ts.flattenDiagnosticMessageText(diagnostic.messageText, " "),
    }));
    return { Path: path, Comments: errors.length > 0 ? [] : DocumentationComments(sourceFile), Errors: errors };
}

/** Writes as JSON what the parser found in each TypeScript file whose path is a line of the standard input. */
function Main(): void {
    const paths = readFileSync(0, "utf8").split("\n").filter(path => path !== "");

    if (paths.length === 0) {
        throw new Error("The standard input named no TypeScript file.");
    }

    const program = ts.createProgram({ rootNames: paths, options: { noLib: true, noResolve: true, types: [] } });
    process.stdout.write(JSON.stringify(paths.map(path => FileComments(program, path))));
}

Main();