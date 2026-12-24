import Assert from "node:assert/strict";
import Path from "node:path";
import Test from "node:test";
import { fileURLToPath } from "node:url";
import { ESLint } from "eslint";
import type { ESLintRules } from "eslint/rules";
import { CreateLintConfig } from "../LintConfig.ts";

/** The severity of a rule that fails the build. */
const _errorSeverity = 2;

/** The rules of libraries that the TypeScript standards ask for and that need no option. */
const _rules: readonly string[] = [
    "@typescript-eslint/consistent-type-imports",
    "@typescript-eslint/no-confusing-void-expression",
    "@typescript-eslint/no-explicit-any",
    "@typescript-eslint/no-implied-eval",
    "@typescript-eslint/no-import-type-side-effects",
    "@typescript-eslint/no-non-null-assertion",
    "@typescript-eslint/no-unsafe-type-assertion",
    "@typescript-eslint/only-throw-error",
    "@typescript-eslint/prefer-nullish-coalescing",
    "@typescript-eslint/prefer-optional-chain",
    "@typescript-eslint/prefer-readonly",
    "@typescript-eslint/switch-exhaustiveness-check",
    "no-eval",
    "no-var",
    "prefer-arrow-callback",
    "prefer-const",
    "prefer-template",
];

/** The rules of libraries that the TypeScript standards ask for with options, with their severity and those options. */
function RulesWithOptions(): Partial<ESLintRules> {
    return {
        "@stylistic/quote-props": [_errorSeverity, "as-needed"],
        "@typescript-eslint/ban-ts-comment": [_errorSeverity,
            { "ts-check": false, "ts-expect-error": true, "ts-ignore": true, "ts-nocheck": true }],
        "@typescript-eslint/no-floating-promises": [_errorSeverity, { ignoreVoid: false }],
        "@typescript-eslint/no-unused-vars": [_errorSeverity,
            { args: "all", caughtErrors: "all", ignoreRestSiblings: false, vars: "all" }],
        "arrow-body-style": [_errorSeverity, "as-needed"],
        curly: [_errorSeverity, "all"],
        "object-shorthand": [_errorSeverity, "always", { avoidExplicitReturnArrows: true }],
    };
}

/** The finished settings of the lint for a file of the name in the folder of the renderer. */
async function SettingsOf(name: string): Promise<ESLint.CalculatedConfig> {
    const folder = Path.resolve(Path.dirname(fileURLToPath(import.meta.url)), "..", "..");
    const eslint = new ESLint({ cwd: folder, overrideConfigFile: true, overrideConfig: CreateLintConfig(folder) });
    const settings = await eslint.calculateConfigForFile(name);
    Assert.ok(settings !== undefined);
    return settings;
}

/** Tests the rules that are on for a file of the name. */
async function TestRules(name: string): Promise<void> {
    const { rules = {}, linterOptions } = await SettingsOf(name);

    await Test(`Each rule that the standards ask for fails the build of ${name}`, () => {
        Assert.deepStrictEqual(_rules.filter(rule => rules[rule]?.[0] !== _errorSeverity), []);
    });

    await Test(`Each rule with options has them for ${name}`, () => {
        const expected = RulesWithOptions();
        const found = Object.fromEntries(Object.keys(expected).map(rule => [rule, rules[rule]] as const));
        Assert.deepStrictEqual(found, expected);
    });

    await Test(`A comment in ${name} turns no rule off`, () => {
        Assert.strictEqual(linterOptions.noInlineConfig, true);
    });
}

for (const name of ["Module.ts", "Module.test.ts", "View.tsx"]) {
    await TestRules(name);
}