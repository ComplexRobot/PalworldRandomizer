import path from "node:path";
import { fileURLToPath } from "node:url";
import stylistic from "@stylistic/eslint-plugin";
import { defineConfig } from "eslint/config";
import tseslint from "typescript-eslint";
import { EditorConfigPlugin, EditorConfigRules } from "./Lint/EditorConfigRules.ts";

export default defineConfig({
    files: ["**/*.ts"],
    extends: [tseslint.configs.strictTypeChecked, tseslint.configs.stylisticTypeChecked],
    languageOptions: {
        parserOptions: {
            projectService: true,
            tsconfigRootDir: path.dirname(fileURLToPath(import.meta.url)),
        },
    },
    plugins: { "@stylistic": stylistic, editorconfig: EditorConfigPlugin },
    rules: {
        "@stylistic/no-tabs": ["error", { allowIndentationTabs: true }],
        ...EditorConfigRules,
    },
});