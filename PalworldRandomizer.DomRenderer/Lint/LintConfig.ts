import { readFileSync } from "node:fs";
import Path from "node:path";
import { fileURLToPath } from "node:url";
import Stylistic, { type UnprefixedRuleOptions } from "@stylistic/eslint-plugin";
import { parseSync } from "editorconfig";
import type { Linter, Rule } from "eslint";
import { defineConfig } from "eslint/config";
import type { ESLintRules } from "eslint/rules";
import checkFile from "eslint-plugin-check-file";
import Functional from "eslint-plugin-functional";
import { createNodeResolver, importX, type rules as ImportRules } from "eslint-plugin-import-x";
import Accessibility from "eslint-plugin-jsx-a11y-x";
import ReactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";
import { CreateCommentGapRule } from "./CommentGapRule.ts";
import { DocumentationConfig } from "./DocumentationConfig.ts";
import { CreateEditorConfigRules } from "./EditorConfigRules.ts";
import { CreateMethodLengthRule } from "./MethodLengthRule.ts";
import { CreateModuleStateRule } from "./ModuleStateRule.ts";
import { CreateFileNameRule, CreatePublicTypeRule } from "./PublicTypeRule.ts";
import { RestrictedEverywhere, RestrictedInDrawing } from "./RestrictedSyntax.ts";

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

/** The names of files in PascalCase, with .test or .d before the extension of the files of tests and declarations. */
const _fileNames = "[A-Z]*([a-zA-Z0-9])?(.test|.d)";

/** The rule of eslint-plugin-check-file that checks the names of files. */
const _fileNameCasing = "check-file/filename-naming-convention";

/** The files whose names a tool dictates: the configuration of ESLint and the declarations of the .NET runtime. */
const _dictatedFiles: readonly string[] = ["eslint.config.ts", "Browser/_framework/dotnet.d.ts"];

/** The most levels that a function may nest, of blocks as well as of callbacks. */
const _nestingLimit = 3;

/** The modules without JSX that start the page of a host and so load the drawing code. */
const _pageStarts: readonly string[] = ["Tauri/AppPage.ts"];

/** The modules of the packages of React and those with JSX, which draw. */
const _drawingModules = "^react(?:-dom)?(?:/|$)|\\.tsx$";

/** The path from this folder to the file with a regular expression on each line but the empty ones and the comments. */
const _abbreviations = "../../.github/checks/Abbreviations.txt";

/** The regular expression of an abbreviation in the wrong case, which matches where one of those in the file does. */
function ReadAbbreviation(): string {
    const folder = Path.dirname(fileURLToPath(import.meta.url));
    const lines = readFileSync(Path.resolve(folder, _abbreviations), "utf8").split("\n");
    return lines.filter(line => line !== "" && !line.startsWith("#")).join("|");
}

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
        "@typescript-eslint/no-floating-promises": ["error", { ignoreVoid: false }],
        "@typescript-eslint/no-import-type-side-effects": "error",
        "@typescript-eslint/no-unsafe-type-assertion": "error",
        "@typescript-eslint/no-unused-vars": UnusedNames(),
        "@typescript-eslint/prefer-readonly": "error",
        "@typescript-eslint/switch-exhaustiveness-check": "error",
        "arrow-body-style": ["error", "as-needed"],
        curly: ["error", "all"],
        "func-style": ["error", "declaration", { allowTypeAnnotation: true }],
        "max-depth": ["error", { max: _nestingLimit }],
        "max-nested-callbacks": ["error", { max: _nestingLimit }],
        "no-eval": "error",
        "no-restricted-syntax": ["error", ...RestrictedEverywhere],
        "object-shorthand": ["error", "always", { avoidExplicitReturnArrows: true }],
        "prefer-arrow-callback": "error",
        "prefer-template": "error",
    };
}

/** The rules of @stylistic that the TypeScript standards ask for beside the rules of the EditorConfig keys. */
function StylisticRules(): Linter.RulesRecord {
    const tabs: UnprefixedRuleOptions["no-tabs"] = [{ allowIndentationTabs: true }];
    const blankLines: UnprefixedRuleOptions["padding-line-between-statements"] = [
        { blankLine: "always", prev: "*", next: ["if", "for", "while", "do", "switch", "try", "block"] }];
    const tagSpaces: UnprefixedRuleOptions["jsx-tag-spacing"] = [
        { afterOpening: "never", beforeClosing: "never", beforeSelfClosing: "always", closingSlash: "never" }];
    const tagNames: UnprefixedRuleOptions["jsx-pascal-case"] = [{ allowAllCaps: true }];
    const braceSpaces: UnprefixedRuleOptions["jsx-curly-spacing"] = [{ when: "never", children: true }];
    return {
        "@stylistic/jsx-curly-spacing": ["error", ...braceSpaces],
        "@stylistic/jsx-equals-spacing": ["error", "never"],
        "@stylistic/jsx-pascal-case": ["error", ...tagNames],
        "@stylistic/jsx-tag-spacing": ["error", ...tagSpaces],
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

/** The rule of eslint-plugin-check-file that fails a file whose name is not in PascalCase. */
function FileNameRules(): Linter.RulesRecord {
    return { [_fileNameCasing]: ["error", Object.fromEntries(_files.map(files => [files, _fileNames] as const))] };
}

/** The configuration that allows the names of files that a tool dictates. */
function DictatedFilesConfig(): Linter.Config {
    return { files: [..._dictatedFiles], rules: { [_fileNameCasing]: "off" } };
}

/** The configuration that keeps rules and calculations out of the conditions of drawing code. */
function DrawingConfig(): Linter.Config {
    return {
        files: ["**/*.tsx"],
        ignores: ["**/*.test.tsx"],
        rules: { "no-restricted-syntax": ["error", ...RestrictedEverywhere, ...RestrictedInDrawing] },
    };
}

/** The configuration that keeps drawing code out of the modules without JSX, so that they run without a page. */
function LogicConfig(): Linter.Config {
    const message = "A module without JSX runs without a page. Move the code that needs React to a .tsx file, or "
        + "import no more than types.";
    const rules: Partial<ESLintRules> = {
        "no-restricted-imports": ["error",
            { patterns: [{ regex: _drawingModules, message, allowTypeImports: true }] }],
    };
    return { files: ["**/*.ts"], ignores: [..._pageStarts], rules };
}

/** Creates the lint configuration of the TypeScript files in the folder. */
export function CreateLintConfig(folder: string) {
    const editorConfigRules = CreateEditorConfigRules(parseSync, ReadAbbreviation());
    const projectRules = {
        "comment-gap": CreateCommentGapRule(),
        "file-name": CreateFileNameRule(),
        "method-length": CreateMethodLengthRule(),
        "no-module-state": CreateModuleStateRule(),
        "one-public-type": CreatePublicTypeRule(),
    };
    return defineConfig({
        files: [..._files],
        extends: [tseslint.configs.strictTypeChecked, tseslint.configs.stylisticTypeChecked,
            ReactHooks.configs.flat.recommended, Accessibility.configs.strict],
        linterOptions: { noInlineConfig: true },
        languageOptions: { parserOptions: { projectService: true, tsconfigRootDir: folder } },
        plugins: {
            "@stylistic": Stylistic,
            "check-file": checkFile,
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
            ...FileNameRules(),
            ...AsErrors(_editorConfigPrefix, editorConfigRules),
            ...AsErrors(_projectPrefix, projectRules),
        },
    }, DictatedFilesConfig(), DrawingConfig(), LogicConfig(), DocumentationConfig(_files));
}