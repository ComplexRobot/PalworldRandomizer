import Path from "node:path";
import type { Rule } from "eslint";
import ts from "typescript";
import { ProgramListener, ReportAt } from "./TypedRules.ts";

/** The flags of the symbols of types: classes, interfaces and type aliases. */
const _typeFlags = ts.SymbolFlags.Class | ts.SymbolFlags.Interface | ts.SymbolFlags.TypeAlias;

/** The flags of the symbols that can hold a function: functions and variables. */
const _functionFlags = ts.SymbolFlags.Function | ts.SymbolFlags.Variable;

/** The types of what a React component returns, by the names that the packages of React give them. */
const _drawnTypes: readonly string[] = ["ReactNode", "ReactElement", "Element"];

/** The message at each public type of a file after the first one. */
const _message = "Give a file at most one public type. Move this type to a file of its own, or do not export it when "
    + "only this file uses it.";

/** The symbol of what the export names, also when the export is an alias of it. */
function ExportedSymbol(symbol: ts.Symbol, checker: ts.TypeChecker): ts.Symbol {
    return (symbol.flags & ts.SymbolFlags.Alias) === 0 ? symbol : checker.getAliasedSymbol(symbol);
}

/** Whether the symbol is a type. */
function IsType(symbol: ts.Symbol): boolean {
    return (symbol.flags & _typeFlags) !== 0;
}

/** Whether a package of React declares the type as what a component returns. */
function IsDrawn(type: ts.Type, program: ts.Program): boolean {
    const symbol = type.aliasSymbol ?? type.getSymbol();
    return symbol !== undefined && _drawnTypes.includes(symbol.name) && (symbol.declarations ?? [])
        .some(declaration => program.isSourceFileFromExternalLibrary(declaration.getSourceFile()));
}

/** Whether the symbol is a React component that is no class: a function that returns what React draws. */
function IsComponent(symbol: ts.Symbol, program: ts.Program): boolean {
    return (symbol.flags & _functionFlags) !== 0 && program.getTypeChecker().getTypeOfSymbol(symbol)
        .getCallSignatures().some(signature => IsDrawn(signature.getReturnType(), program));
}

/**
 * The first declaration of each symbol that passes the check, that the file declares and that its module exports in any
 * way, in their order.
 */
function PublicDeclarations(file: ts.SourceFile, checker: ts.TypeChecker,
    isCounted: (symbol: ts.Symbol) => boolean): readonly ts.Declaration[] {
    const fileModule = checker.getSymbolAtLocation(file);
    const exported = fileModule === undefined ? [] : checker.getExportsOfModule(fileModule);
    const declarations = exported.map(symbol => ExportedSymbol(symbol, checker))
        .filter(isCounted)
        .flatMap(symbol => symbol.declarations?.find(declaration => declaration.getSourceFile() === file) ?? []);
    return [...new Set(declarations)].sort((first, second) => first.getStart(file) - second.getStart(file));
}

/** The name of the file at the path up to its first period, which leaves out .test and .d as well as the extension. */
function NameOfFile(filePath: string): string {
    return Path.basename(filePath).replace(/\..*$/, "");
}

/** Creates the rule that fails each type that a file exports after its first one. */
export function CreatePublicTypeRule(): Rule.RuleModule {
    return {
        meta: { type: "suggestion", schema: [] },

        /** Reports each public type of the file after its first one. */
        create(context) {
            return ProgramListener(context, (file, program) => {
                PublicDeclarations(file, program.getTypeChecker(), IsType).slice(1).forEach(declaration => {
                    ReportAt(context, declaration, _message);
                });
            });
        },
    };
}

/** Creates the rule that fails a file with public types or React components that has the name of none of them. */
export function CreateFileNameRule(): Rule.RuleModule {
    return {
        meta: { type: "suggestion", schema: [] },

        /** Reports the first public type or component of the file when the file has the name of none of them. */
        create(context) {
            return ProgramListener(context, (file, program) => {
                const declarations = PublicDeclarations(file, program.getTypeChecker(),
                    symbol => IsType(symbol) || IsComponent(symbol, program));
                const names = declarations
                    .flatMap(declaration => ts.getNameOfDeclaration(declaration)?.getText(file) ?? []);
                const [first] = declarations;

                if (first !== undefined && !names.includes(NameOfFile(context.physicalFilename))) {
                    ReportAt(context, first,
                        `Name the file after its public type or component: ${names.join(" or ")}.`);
                }
            });
        },
    };
}