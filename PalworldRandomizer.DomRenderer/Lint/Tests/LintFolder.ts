import Assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import Test from "node:test";
import { fileURLToPath } from "node:url";
import { ESLint, type Linter } from "eslint";
import { CreateLintConfig } from "../LintConfig.ts";

/** A file of a test folder that the lint must pass, or fail with the messages expected. */
export interface ILintCase {
    /** The path of the file in the test folder, with forward slashes. */
    readonly Path: string;

    /** The text of the file. */
    readonly Text: string;

    /** Each message that the lint must give the file, as its rule and line, such as editorconfig/max-len:3. */
    readonly Expected: readonly string[];
}

/** The folder of the renderer, whose compiler options the test folders take. */
const _rendererFolder = Path.resolve(Path.dirname(fileURLToPath(import.meta.url)), "..", "..");

/** The rule that a message without a rule names, which is a directive that noInlineConfig turns into a warning. */
const _inlineConfig = "inline-config";

/** The lines joined with line feeds, without a line break at the end. */
export function Code(...lines: readonly string[]): string {
    return lines.join("\n");
}

/** A case of the file at the path with the lines given, which must get exactly the messages expected. */
export function Case(filePath: string, expected: readonly string[], ...lines: readonly string[]): ILintCase {
    return { Path: filePath, Text: Code(...lines), Expected: expected };
}

/** The text of the .editorconfig of the repo. */
export function RepoEditorConfig(): string {
    return readFileSync(Path.resolve(_rendererFolder, "..", ".editorconfig"), "utf8");
}

/** Writes the text to the file at the path in the folder, and makes the folders on the path. */
export function WriteFile(folder: string, filePath: string, text: string): void {
    const target = Path.resolve(folder, filePath);
    mkdirSync(Path.dirname(target), { recursive: true });
    writeFileSync(target, text, "utf8");
}

/** The tsconfig.json of a test folder, which takes the compiler options of the renderer but its type packages. */
function TestConfig(): string {
    const renderer = JSON.stringify(Path.resolve(_rendererFolder, "tsconfig.json"));
    return `{ "extends": ${renderer}, "compilerOptions": { "rootDir": ".", "types": [] }, "include": ["**/*.ts"] }`;
}

/** Makes a test folder with the files, the .editorconfig of the repo and the compiler options of the renderer. */
export function CreateFolder(files: readonly ILintCase[]): string {
    const folder = realpathSync.native(mkdtempSync(Path.join(tmpdir(), "typescript-rules-")));
    WriteFile(folder, ".editorconfig", RepoEditorConfig());
    WriteFile(folder, "package.json", "{ \"type\": \"module\" }");
    WriteFile(folder, "tsconfig.json", TestConfig());
    files.forEach(file => {
        WriteFile(folder, file.Path, file.Text);
    });
    return folder;
}

/** Deletes the test folder. */
export function DeleteFolder(folder: string): void {
    rmSync(folder, { recursive: true, force: true });
}

/**
 * Lints the files at the paths in the folder with the entry points and the stand-ins for outside APIs given, and gives
 * the messages of each path.
 */
export async function LintFolder(folder: string, filePaths: readonly string[], entryPoints: readonly string[],
    standIns: readonly string[]): Promise<ReadonlyMap<string, readonly Linter.LintMessage[]>> {
    const config = CreateLintConfig(folder, entryPoints, standIns);
    const eslint = new ESLint({ cwd: folder, overrideConfigFile: true, overrideConfig: config });
    const results = await eslint.lintFiles([...filePaths]);
    return new Map(results.map(result => [RelativePath(folder, result.filePath), result.messages] as const));
}

/** The path of the file relative to the folder, with forward slashes. */
function RelativePath(folder: string, filePath: string): string {
    return Path.relative(folder, filePath).replaceAll("\\", "/");
}

/** The message as its rule and line, such as editorconfig/max-len:3. */
function Describe(message: Linter.LintMessage): string {
    return `${message.ruleId ?? _inlineConfig}:${String(message.line)}`;
}

/**
 * Lints the cases in a new test folder with the entry points and the stand-ins for outside APIs given, and tests that
 * each file gets exactly the messages it expects.
 */
export async function TestCases(cases: readonly ILintCase[], entryPoints: readonly string[],
    standIns: readonly string[]): Promise<void> {
    const folder = CreateFolder(cases);

    try {
        const found = await LintFolder(folder, cases.map(lintCase => lintCase.Path), entryPoints, standIns);

        for (const lintCase of cases) {
            await Test(lintCase.Path, () => {
                const messages = found.get(lintCase.Path) ?? [];
                const details = messages.map(message => `${Describe(message)} ${message.message}`).join("\n");
                Assert.deepStrictEqual(messages.map(Describe).sort(), [...lintCase.Expected].sort(), details);
            });
        }
    } finally {
        DeleteFolder(folder);
    }
}