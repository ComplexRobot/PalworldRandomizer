import path from "node:path";
import type { Rule } from "eslint";
import { ImportGraph } from "./ImportGraph.ts";
import { ProgramOf, ReportAt, SourceFileOf } from "./TypedRules.ts";

/** Reports each import of the module that starts a chain of imports, type-only ones included, back to the module. */
function CheckCycles(context: Rule.RuleContext): void {
    const program = ProgramOf(context);
    const file = SourceFileOf(context, program);
    const graph = new ImportGraph(program);

    for (const found of graph.ImportsOf(file)) {
        const chain = graph.PathBetween(found.Target, file);

        if (chain !== null) {
            const names = [file, ...chain].map(module => path.basename(module.fileName));
            ReportAt(context, found.Node, `This import closes the import cycle ${names.join(" -> ")}.`);
        }
    }
}

/** Creates the rule that fails on modules that import each other in a cycle, through type-only imports too. */
export function CreateImportCycleRule(): Rule.RuleModule {
    return {
        meta: { type: "problem", schema: [] },
        create: context => ({
            Program: () => {
                CheckCycles(context);
            },
        }),
    };
}