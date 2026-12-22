import type { Rule } from "eslint";
import ts from "typescript";
import { ProgramListener, ReportAt } from "./TypedRules.ts";

/** The flags of the symbols of types: classes, interfaces and type aliases. */
const _typeFlags = ts.SymbolFlags.Class | ts.SymbolFlags.Interface | ts.SymbolFlags.TypeAlias;

/** The message at each public type of a file after the first one. */
const _message = "Give a file at most one public type. Move this type to a file of its own, or do not export it when "
    + "only this file uses it.";

/** The symbol of what the export names, also when the export is an alias of it. */
function ExportedSymbol(symbol: ts.Symbol, checker: ts.TypeChecker): ts.Symbol {
    return (symbol.flags & ts.SymbolFlags.Alias) === 0 ? symbol : checker.getAliasedSymbol(symbol);
}

/** The first declaration of each type that the file declares and its module exports in any way, in their order. */
function PublicTypes(file: ts.SourceFile, checker: ts.TypeChecker): readonly ts.Node[] {
    const fileModule = checker.getSymbolAtLocation(file);
    const exported = fileModule === undefined ? [] : checker.getExportsOfModule(fileModule);
    const types = exported.map(symbol => ExportedSymbol(symbol, checker))
        .filter(symbol => (symbol.flags & _typeFlags) !== 0)
        .flatMap(symbol => symbol.declarations?.find(declaration => declaration.getSourceFile() === file) ?? []);
    return [...new Set(types)].sort((first, second) => first.getStart(file) - second.getStart(file));
}

/** Creates the rule that fails each type that a file exports after its first one. */
export function CreatePublicTypeRule(): Rule.RuleModule {
    return {
        meta: { type: "suggestion", schema: [] },
        create: context => ProgramListener(context, (file, program) => {
            PublicTypes(file, program.getTypeChecker()).slice(1).forEach(type => {
                ReportAt(context, type, _message);
            });
        }),
    };
}