import type { Rule } from "eslint";
import { CreateBlankLineRule } from "./BlankLineRule.ts";
import { CreateDocumentationRule } from "./DocumentationRule.ts";
import { CreateEmptyCatchRule } from "./EmptyCatchRule.ts";
import { CreateImportCycleRule } from "./ImportCycleRule.ts";
import { CreateModuleStateRule } from "./ModuleStateRule.ts";
import { CreateUnusedModulesRule } from "./UnusedModulesRule.ts";

/** Creates the rules of the project for the standards that no preset checks, by name, with the entry points given. */
export function CreateProjectRules(folder: string,
    entryPoints: readonly string[]): Readonly<Record<string, Rule.RuleModule>> {
    return {
        "blank-line-before-block": CreateBlankLineRule(),
        "documentation-comments": CreateDocumentationRule(),
        "no-empty-catch": CreateEmptyCatchRule(),
        "no-import-cycles": CreateImportCycleRule(),
        "no-module-state": CreateModuleStateRule(),
        "no-unused-modules": CreateUnusedModulesRule(folder, entryPoints),
    };
}