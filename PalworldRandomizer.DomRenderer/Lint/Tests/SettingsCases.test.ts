import Assert from "node:assert/strict";
import Test from "node:test";
import { Case, CreateFolder, DeleteFolder, LintFolder, RepoEditorConfig, WriteFile } from "./LintFolder.ts";

/** The sections of the repo's .editorconfig that apply to TypeScript files. */
const _typeScriptSections: ReadonlySet<string> = new Set(["[*]", "[*.ts]"]);

/** The severity of a lint message that fails the build. */
const _errorSeverity = 2;

/** A line that the section for one folder makes too long, and the sections for every TypeScript file allow. */
const _wideLine = `    return "${"b".repeat(50)}";`;

/** The key that the line gives TypeScript files in the section, or null when it gives them none. */
function KeyAt(section: string, line: string): string | null {
    const match = /^(\w+) = /.exec(line);
    return match === null || !_typeScriptSections.has(section) ? null : match[1] ?? null;
}

/** The keys that the .editorconfig text gives TypeScript files, each once. */
function KeysOf(text: string): readonly string[] {
    let section = "";
    const keys = new Set<string>();

    for (const line of text.split("\n")) {
        section = line.startsWith("[") ? line : section;
        const key = KeyAt(section, line);

        if (key !== null) {
            keys.add(key);
        }
    }

    return [...keys];
}

/** The text with each line that gives TypeScript files the key replaced by the new line, or left out for null. */
function ReplaceKey(text: string, key: string, newLine: string | null): string {
    let section = "";
    const lines: string[] = [];

    for (const line of text.split("\n")) {
        section = line.startsWith("[") ? line : section;

        if (KeyAt(section, line) !== key) {
            lines.push(line);
        } else if (newLine !== null) {
            lines.push(newLine);
        }
    }

    return lines.join("\n");
}

/** Tests that a rule fails a clean file with an error that names the key when the .editorconfig holds the text. */
async function TestFails(folder: string, name: string, key: string, editorConfig: string): Promise<void> {
    await Test(name, async () => {
        WriteFile(folder, ".editorconfig", editorConfig);
        const messages = (await LintFolder(folder, ["Clean.ts"], ["Clean.ts"], [])).get("Clean.ts") ?? [];
        const named = messages.filter(message => message.severity === _errorSeverity && message.message.includes(key)
            && message.ruleId?.startsWith("editorconfig/") === true);
        Assert.ok(named.length > 0, messages.map(message => `${String(message.ruleId)} ${message.message}`).join("\n"));
    });
}

/** Tests that a narrow section for one folder applies to the files in that folder only. */
async function TestFolderSection(folder: string, text: string): Promise<void> {
    await Test("A section for one folder applies to its files only", async () => {
        WriteFile(folder, ".editorconfig", `${text}\n\n[Narrow/*.ts]\nmax_line_length = 40\n`);
        const found = await LintFolder(folder, ["Wide.ts", "Narrow/Wide.ts"], ["Wide.ts", "Narrow/Wide.ts"], []);
        Assert.deepStrictEqual(found.get("Wide.ts")?.map(message => message.ruleId), []);
        Assert.deepStrictEqual(found.get("Narrow/Wide.ts")?.map(message => message.ruleId), ["editorconfig/max-len"]);
    });
}

/** The lines of a documented function that returns a text whose line is the wide line. */
const _wideFunction: readonly string[] = ["/** A wide text. */", "export function Wide(): string {", _wideLine, "}"];

const _text = RepoEditorConfig();
const _folder = CreateFolder([
    Case("Clean.ts", [], "/** Always one. */", "export function One(): number {", "    return 1;", "}"),
    Case("Wide.ts", [], ..._wideFunction),
    Case("Narrow/Wide.ts", [], ..._wideFunction),
]);

try {
    await Test("The repo's .editorconfig gives TypeScript files keys", () => {
        Assert.ok(KeysOf(_text).length > 0);
    });

    for (const key of KeysOf(_text)) {
        const unsupported = ReplaceKey(_text, key, `${key} = unsupported`);
        await TestFails(_folder, `${key} with an unsupported value`, key, unsupported);
        await TestFails(_folder, `${key} left out`, key, ReplaceKey(_text, key, null));
    }

    await TestFails(_folder, "An unknown key", "palworld_ts_unknown", `${_text}\n[*.ts]\npalworld_ts_unknown = true\n`);
    await TestFolderSection(_folder, _text);
} finally {
    DeleteFolder(_folder);
}