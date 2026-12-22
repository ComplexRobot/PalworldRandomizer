import Stylistic, { type UnprefixedRuleOptions } from "@stylistic/eslint-plugin";
import { parseSync } from "editorconfig";
import type { Linter, Rule } from "eslint";
import { defineConfig } from "eslint/config";
import type { ESLintRules } from "eslint/rules";
import Functional from "eslint-plugin-functional";
import { createNodeResolver, importX, type rules as ImportRules } from "eslint-plugin-import-x";
import { jsdoc } from "eslint-plugin-jsdoc";
import Accessibility from "eslint-plugin-jsx-a11y-x";
import ReactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";
import { CreateEditorConfigRules } from "./EditorConfigRules.ts";
import { CreateModuleStateRule } from "./ModuleStateRule.ts";

/** The options of no-let of eslint-plugin-functional, as its rule module types them. */
type NoLetOptions = NonNullable<(typeof Functional.rules)["no-let"]["defaultOptions"]>;

/** The options of no-cycle of eslint-plugin-import-x, as its rule module types them. */
type NoCycleOptions = NonNullable<(typeof ImportRules)["no-cycle"]["defaultOptions"]>;

/** The prefix of the rules of the EditorConfig keys. */
const _editorConfigPrefix = "editorconfig";

/** The prefix of the rules of the project. */
const _projectPrefix = "palworld";

/** The extensions of the files that the lint checks. */
const _extensions: readonly string[] = [".ts", ".tsx"];

/** The files that the lint checks. */
const _files: readonly string[] = _extensions.map(extension => `**/*${extension}`);

/** The most lines a function may span, from its declaration through its closing line. */
const _functionLineLimit = 60;

/** The most levels of blocks that a function may nest. */
const _nestingLimit = 3;

/** The message of a restricted way to insert markup. */
const _markupMessage = "Insert data as text or control values, not as HTML.";

/**
 * The declarations that need a documentation comment beside classes and named functions: interfaces, type aliases,
 * functions declared without a body, the members of classes but static blocks and the members of interfaces.
 */
const _documentedDeclarations: readonly string[] = ["TSInterfaceDeclaration", "TSTypeAliasDeclaration",
    "TSDeclareFunction", "ClassBody > :not(StaticBlock)", "TSInterfaceBody > *"];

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
            },
            { selector: "JSXAttribute[name.name='dangerouslySetInnerHTML']", message: _markupMessage },
            {
                selector: "CatchClause > BlockStatement:not(:has(> :not(EmptyStatement)))",
                message: "A catch must hold a statement that handles the error or throws it again.",
            }],
        "object-shorthand": ["error", "always"],
        "prefer-arrow-callback": "error",
        "prefer-template": "error",
    };
}

/** The rules of @stylistic that the TypeScript standards ask for beside the rules of the EditorConfig keys. */
function StylisticRules(): Linter.RulesRecord {
    const tabs: UnprefixedRuleOptions["no-tabs"] = [{ allowIndentationTabs: true }];
    const blankLines: UnprefixedRuleOptions["padding-line-between-statements"] = [
        { blankLine: "always", prev: "*", next: ["if", "for", "while", "do", "switch", "try", "block"] }];
    return {
        "@stylistic/no-tabs": ["error", ...tabs],
        "@stylistic/padding-line-between-statements": ["error", ...blankLines],
        "@stylistic/quote-props": ["error", "as-needed"],
    };
}

/** The options of no-let that allow let in functions, where a variable holds no state between calls. */
function NoLetOptionsOf(): NoLetOptions {
    return [{ allowInForLoopInit: false, allowInFunctions: true }];
}

/** The options of no-cycle that also follow type-only imports and skip packages, which cannot import a module back. */
function NoCycleOptionsOf(): NoCycleOptions {
    return [{ ignoreExternal: true, includeTypes: true }];
}

/** The rules of eslint-plugin-functional and eslint-plugin-import-x that the TypeScript standards ask for. */
function ModuleRules(): Linter.RulesRecord {
    return {
        "functional/no-let": ["error", ...NoLetOptionsOf()],
        "import-x/no-cycle": ["error", ...NoCycleOptionsOf()],
    };
}

/** The configuration of eslint-plugin-jsdoc that fails a declaration without a documentation comment and summary. */
function DocumentationConfig(): Linter.Config {
    return jsdoc({
        files: [..._files],
        rules: {
            "jsdoc/check-alignment": "error",
            "jsdoc/require-description": ["error", { contexts: ["any"] }],
            "jsdoc/require-jsdoc": ["error", {
                publicOnly: false,
                require: { ClassDeclaration: true, FunctionDeclaration: true },
                contexts: [..._documentedDeclarations],
            }],
        },
    });
}

/** Creates the lint configuration of the TypeScript files in the folder. */
export function CreateLintConfig(folder: string) {
    const editorConfigRules = CreateEditorConfigRules(parseSync);
    const projectRules = { "no-module-state": CreateModuleStateRule() };
    return defineConfig({
        files: [..._files],
        extends: [tseslint.configs.strictTypeChecked, tseslint.configs.stylisticTypeChecked,
            ReactHooks.configs.flat.recommended, Accessibility.configs.strict],
        linterOptions: { noInlineConfig: true },
        languageOptions: { parserOptions: { projectService: true, tsconfigRootDir: folder } },
        plugins: {
            "@stylistic": Stylistic,
            functional: Functional,
            "import-x": importX,
            [_editorConfigPrefix]: { rules: editorConfigRules },
            [_projectPrefix]: { rules: projectRules },
        },
        settings: {
            "import-x/extensions": _extensions,
            "import-x/parsers": { "@typescript-eslint/parser": _extensions },
            "import-x/resolver-next": [createNodeResolver()],
        },
        rules: {
            ...SyntaxRules(),
            ...StylisticRules(),
            ...ModuleRules(),
            ...AsErrors(_editorConfigPrefix, editorConfigRules),
            ...AsErrors(_projectPrefix, projectRules),
        },
    }, DocumentationConfig());
}