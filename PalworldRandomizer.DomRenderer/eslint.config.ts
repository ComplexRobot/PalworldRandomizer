import path from "node:path";
import { fileURLToPath } from "node:url";
import stylistic from "@stylistic/eslint-plugin";
import { parseSync, type Props } from "editorconfig";
import type { Linter } from "eslint";
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";

/**
 * The path of this file. Its EditorConfig settings are those of every TypeScript file of the project.
 */
const configFile = fileURLToPath(import.meta.url);

/**
 * The EditorConfig keys that the formatting rules follow.
 */
type FormattingKey = "charset" | "end_of_line" | "indent_size" | "indent_style" | "insert_final_newline"
    | "max_line_length" | "trim_trailing_whitespace";

/**
 * Reads the value that `.editorconfig` gives a key for this file.
 * @param settings - The EditorConfig settings of this file.
 * @param key - The key to read.
 * @returns The value of the key.
 * @throws Error when `.editorconfig` leaves the key unset.
 */
function read(settings: Props, key: FormattingKey): unknown {
    const value: unknown = settings[key];

    if (value === undefined || value === "unset") {
        throw new Error(`.editorconfig sets no ${key} for ${configFile}`);
    }

    return value;
}

/**
 * Reads a key whose value is one of a fixed set of choices.
 * @param settings - The EditorConfig settings of this file.
 * @param key - The key to read.
 * @param choices - The values the key may have.
 * @returns The value of the key.
 * @throws Error when the value is none of the choices.
 */
function choose<Choice extends string>(settings: Props, key: FormattingKey, choices: readonly Choice[]): Choice {
    const value = read(settings, key);
    const choice = choices.find(candidate => candidate === value);

    if (choice === undefined) {
        throw new Error(`.editorconfig sets ${key} to ${String(value)}, not one of ${choices.join(", ")}`);
    }

    return choice;
}

/**
 * Reads a key whose value is true or false.
 * @param settings - The EditorConfig settings of this file.
 * @param key - The key to read.
 * @returns The value of the key.
 * @throws Error when the value is not true or false.
 */
function flag(settings: Props, key: FormattingKey): boolean {
    const value = read(settings, key);

    if (typeof value !== "boolean") {
        throw new Error(`.editorconfig sets ${key} to ${String(value)}, not true or false`);
    }

    return value;
}

/**
 * Reads a key whose value is a count of characters.
 * @param settings - The EditorConfig settings of this file.
 * @param key - The key to read.
 * @returns The value of the key.
 * @throws Error when the value is not a whole number above zero.
 */
function count(settings: Props, key: FormattingKey): number {
    const value = read(settings, key);

    if (typeof value !== "number" || !Number.isInteger(value) || value < 1) {
        throw new Error(`.editorconfig sets ${key} to ${String(value)}, not a whole number above zero`);
    }

    return value;
}

/**
 * The lint rules that hold every TypeScript file to the EditorConfig settings of this file.
 * @param settings - The EditorConfig settings of this file.
 * @returns The rules with their options.
 */
function formattingRules(settings: Props): Linter.RulesRecord {
    const indentSize = count(settings, "indent_size");
    const spaces = choose(settings, "indent_style", ["space", "tab"]) === "space";
    const lineLength = read(settings, "max_line_length") === "off" ? null : count(settings, "max_line_length");
    return {
        "unicode-bom": ["error", choose(settings, "charset", ["utf-8", "utf-8-bom"]) === "utf-8" ? "never" : "always"],
        "@stylistic/linebreak-style": ["error", choose(settings, "end_of_line", ["lf", "crlf"]) === "lf"
            ? "unix"
            : "windows"],
        "@stylistic/indent": ["error", spaces ? indentSize : "tab"],
        "@stylistic/no-tabs": spaces ? "error" : "off",
        "@stylistic/no-trailing-spaces": flag(settings, "trim_trailing_whitespace") ? "error" : "off",
        "@stylistic/eol-last": ["error", flag(settings, "insert_final_newline") ? "always" : "never"],
        "@stylistic/max-len": lineLength === null ? "off" : ["error", { code: lineLength, tabWidth: indentSize }],
    };
}

export default defineConfig({
    files: ["**/*.ts"],
    extends: [tseslint.configs.strictTypeChecked, tseslint.configs.stylisticTypeChecked],
    languageOptions: {
        parserOptions: {
            projectService: true,
            tsconfigRootDir: path.dirname(configFile),
        },
    },
    plugins: { "@stylistic": stylistic },
    rules: formattingRules(parseSync(configFile)),
});