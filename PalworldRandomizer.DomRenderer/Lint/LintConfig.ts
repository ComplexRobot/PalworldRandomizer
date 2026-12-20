import Stylistic, { type UnprefixedRuleOptions } from "@stylistic/eslint-plugin";
import { parseSync } from "editorconfig";
import type { Linter, Rule } from "eslint";
import { defineConfig } from "eslint/config";
import type { ESLintRules } from "eslint/rules";
import tseslint from "typescript-eslint";
import { CreateEditorConfigRules } from "./EditorConfigRules.ts";
import { CreateProjectRules } from "./ProjectRules.ts";

/** The prefix of the rules of the EditorConfig keys. */
const _editorConfigPrefix = "editorconfig";

/** The prefix of the rules of the project. */
const _projectPrefix = "palworld";

/** The most lines a function may span, from its declaration through its closing line. */
const _functionLineLimit = 60;

/** The most levels of blocks that a function may nest. */
const _nestingLimit = 3;

/** The message of a restricted way to insert markup. */
const _markupMessage = "Insert data as text or control values, not as HTML.";

/** Turns each rule on as an error under the prefix of its plugin. */
function AsErrors(prefix: string, rules: Readonly<Record<string, Rule.RuleModule>>): Linter.RulesRecord {
    return Object.fromEntries(Object.keys(rules).map(name => [`${prefix}/${name}`, "error"] as const));
}

/** The options of no-unused-vars that check every name, with no exemption for a leading underscore. */
function UnusedNames(): ESLintRules["no-unused-vars"] {
    return ["error", { args: "all", caughtErrors: "all", ignoreRestSiblings: false, vars: "all" }];
}

/** The rules of ESLint and typescript-eslint that the TypeScript standards ask for beyond the presets. */
function SyntaxRules(): Partial<ESLintRules> {
    return {
        "@typescript-eslint/ban-ts-comment": ["error",
            { "ts-check": false, "ts-expect-error": true, "ts-ignore": true, "ts-nocheck": true }],
        "@typescript-eslint/consistent-type-imports": "error",
        "@typescript-eslint/no-import-type-side-effects": "error",
        "@typescript-eslint/no-unused-vars": UnusedNames(),
        "@typescript-eslint/prefer-readonly": "error",
        "@typescript-eslint/switch-exhaustiveness-check": "error",
        "arrow-body-style": ["error", "as-needed"],
        curly: ["error", "all"],
        "max-depth": ["error", { max: _nestingLimit }],
        "max-lines-per-function": ["error",
            { max: _functionLineLimit, skipBlankLines: false, skipComments: false, IIFEs: true }],
        "no-eval": "error",
        "no-restricted-syntax": ["error",
            { selector: "TSEnumDeclaration", message: "Use a union of literal types for a fixed set of choices." },
            {
                selector: "AssignmentExpression > MemberExpression.left[property.name=/^(innerHTML|outerHTML)$/]",
                message: _markupMessage,
            },
            {
                selector: "CallExpression[callee.property.name="
                    + "/^(insertAdjacentHTML|setHTMLUnsafe|createContextualFragment)$/]",
                message: _markupMessage,
            },
            {
                selector: "CallExpression[callee.object.name='document'][callee.property.name=/^(write|writeln)$/]",
                message: _markupMessage,
            }],
        "object-shorthand": ["error", "always"],
        "prefer-arrow-callback": "error",
        "prefer-template": "error",
    };
}

/** The rules of @stylistic that the TypeScript standards ask for beside the rules of the EditorConfig keys. */
function StylisticRules(): Linter.RulesRecord {
    const tabs: UnprefixedRuleOptions["no-tabs"] = [{ allowIndentationTabs: true }];
    return {
        "@stylistic/no-tabs": ["error", ...tabs],
        "@stylistic/quote-props": ["error", "as-needed"],
    };
}

/**
 * Creates the lint configuration of the TypeScript files in the folder, with the entry points and the hand-written
 * declaration files that stand in for outside APIs given as paths relative to the folder.
 */
export function CreateLintConfig(folder: string, entryPoints: readonly string[], standIns: readonly string[]) {
    const editorConfigRules = CreateEditorConfigRules(parseSync, folder, standIns);
    const projectRules = CreateProjectRules(folder, entryPoints);
    return defineConfig({
        files: ["**/*.ts"],
        extends: [tseslint.configs.strictTypeChecked, tseslint.configs.stylisticTypeChecked],
        linterOptions: { noInlineConfig: true },
        languageOptions: { parserOptions: { projectService: true, tsconfigRootDir: folder } },
        plugins: {
            "@stylistic": Stylistic,
            [_editorConfigPrefix]: { rules: editorConfigRules },
            [_projectPrefix]: { rules: projectRules },
        },
        rules: {
            ...SyntaxRules(),
            ...StylisticRules(),
            ...AsErrors(_editorConfigPrefix, editorConfigRules),
            ...AsErrors(_projectPrefix, projectRules),
        },
    });
}