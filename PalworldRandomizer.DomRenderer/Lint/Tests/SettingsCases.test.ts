import Assert from "node:assert/strict";
import Path from "node:path";
import Test from "node:test";
import { parseSync } from "editorconfig";
import { KeysOfOtherChecks } from "../EditorConfigRules.ts";
import type { ILintCase } from "./ILintCase.ts";
import { Case, InFolder, LintFolder, RepoEditorConfig, WriteFile } from "./LintFolder.ts";

/** The severity of a lint message that fails the build. */
const _errorSeverity = 2;

/** The lines of a documented function whose one statement is indented by four spaces. */
const _indentedFunction: readonly string[] = ["/** Always one. */", "export function One(): number {", "    return 1;",
    "}"];

/** The keys that the lint reads of those that the repo's .editorconfig gives the file at the path in the folder. */
function KeysOf(folder: string, filePath: string): readonly string[] {
    const keys = Object.keys(parseSync(Path.join(folder, filePath)));
    return keys.filter(key => !KeysOfOtherChecks.includes(key));
}

/** The .editorconfig text with a section after it that gives TypeScript files the key with the value. */
function WithTypeScriptKey(text: string, key: string, value: string): string {
    return `${text}\n\n[*.{ts,tsx}]\n${key} = ${value}\n`;
}

/** Tests that a rule fails a clean file with an error that names the key when the .editorconfig holds the text. */
async function TestFails(folder: string, name: string, key: string, editorConfig: string): Promise<void> {
    await Test(name, async () => {
        WriteFile(folder, ".editorconfig", editorConfig);
        const messages = (await LintFolder(folder, ["Clean.ts"])).get("Clean.ts") ?? [];
        const named = messages.filter(message => message.severity === _errorSeverity && message.message.includes(key)
            && message.ruleId?.startsWith("editorconfig/") === true);
        Assert.ok(named.length > 0, messages.map(message => `${String(message.ruleId)} ${message.message}`).join("\n"));
    });
}

/** Tests that a narrow section for one folder applies to the files in that folder only. */
async function TestFolderSection(folder: string, text: string): Promise<void> {
    await Test("A section for one folder applies to its files only", async () => {
        WriteFile(folder, ".editorconfig", `${text}\n\n[Narrow/*.ts]\nindent_size = 2\n`);
        const messagesByPath = await LintFolder(folder, ["Indented.ts", "Narrow/Indented.ts"]);
        Assert.deepStrictEqual(messagesByPath.get("Indented.ts")?.map(message => message.ruleId), []);
        Assert.deepStrictEqual(messagesByPath.get("Narrow/Indented.ts")?.map(message => message.ruleId),
            ["editorconfig/indent"]);
    });
}

/** The text of the repo's .editorconfig. */
const _text = RepoEditorConfig();
/** A clean file, and a file in the folder and one in a narrow folder whose section asks for less indentation. */
const _files: readonly ILintCase[] = [
    Case("Clean.ts", [], ..._indentedFunction),
    Case("Indented.ts", [], ..._indentedFunction),
    Case("Narrow/Indented.ts", [], ..._indentedFunction),
];

await InFolder(_files, async folder => {
    const keys = KeysOf(folder, "Clean.ts");
    await Test("The repo's .editorconfig gives TypeScript files keys that the lint reads", () => {
        Assert.ok(keys.length > 0);
    });

    for (const key of keys) {
        await TestFails(folder, `${key} with an unsupported value`, key, WithTypeScriptKey(_text, key, "unsupported"));
        await TestFails(folder, `${key} left out`, key, WithTypeScriptKey(_text, key, "unset"));
    }

    await TestFails(folder, "An unknown key", "palworld_ts_unknown", WithTypeScriptKey(_text, "palworld_ts_unknown",
        "true"));
    await TestFolderSection(folder, _text);
});