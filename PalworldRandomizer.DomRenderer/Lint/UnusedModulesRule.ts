import path from "node:path";
import type { Rule } from "eslint";
import ts from "typescript";
import { ImportGraph } from "./ImportGraph.ts";
import { ProgramOf, ReportAt, SourceFileOf } from "./TypedRules.ts";

/** The modules of the program at the paths of the entry points, each of which must be a file. */
function EntryPointsIn(program: ts.Program, entryPoints: readonly string[]): readonly ts.SourceFile[] {
    return entryPoints.flatMap(entryPoint => {
        if (!ts.sys.fileExists(entryPoint)) {
            throw new Error(`The entry point ${entryPoint} does not exist. List only modules that a host loads.`);
        }

        const file = program.getSourceFile(entryPoint);
        return file === undefined ? [] : [file];
    });
}

/** The names of the exports of the module that the reached modules import, or null when one may import any. */
function UsedNames(graph: ImportGraph, reached: ReadonlySet<ts.SourceFile>,
    file: ts.SourceFile): ReadonlySet<string> | null {
    const used = new Set<string>();

    for (const importer of reached) {
        for (const found of graph.ImportsOf(importer).filter(candidate => candidate.Target === file)) {
            if (found.Names === null) {
                return null;
            }

            found.Names.forEach(name => used.add(name));
        }
    }

    return used;
}

/** Reports the module when no entry point reaches it, and each of its exports that no reached module imports. */
function CheckModule(context: Rule.RuleContext, folder: string, entryPoints: readonly string[]): void {
    const program = ProgramOf(context);
    const file = SourceFileOf(context, program);
    const entries = EntryPointsIn(program, entryPoints.map(entryPoint => path.resolve(folder, entryPoint)));

    if (file.isDeclarationFile || entries.includes(file)) {
        return;
    }

    const graph = new ImportGraph(program);
    const reached = graph.Reachable(entries);

    if (!reached.has(file)) {
        ReportAt(context, file.statements[0] ?? file, "No entry point imports this module, directly or through "
            + "other modules. Import it, list it as an entry point or delete it.");
        return;
    }

    const used = UsedNames(graph, reached, file);
    const checker = program.getTypeChecker();
    const moduleSymbol = checker.getSymbolAtLocation(file);

    if (used === null || moduleSymbol === undefined) {
        return;
    }

    for (const exported of checker.getExportsOfModule(moduleSymbol).filter(candidate => !used.has(candidate.name))) {
        const declaration = exported.declarations?.[0] ?? file;
        ReportAt(context, ts.getNameOfDeclaration(declaration) ?? declaration, "No module that an entry point "
            + `reaches imports the export ${exported.name}. Make it private to its module or delete it.`);
    }
}

/** Creates the rule that fails on modules that no entry point reaches and on exports that no reached module imports. */
export function CreateUnusedModulesRule(folder: string, entryPoints: readonly string[]): Rule.RuleModule {
    return {
        meta: { type: "problem", schema: [] },
        create: context => ({
            Program: () => {
                CheckModule(context, folder, entryPoints);
            },
        }),
    };
}