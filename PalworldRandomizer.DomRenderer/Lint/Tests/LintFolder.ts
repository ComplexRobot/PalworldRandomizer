import Assert from "node:assert/strict";
import {
    mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, symlinkSync, writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import Test from "node:test";
import { fileURLToPath } from "node:url";
import { ESLint, type Linter } from "eslint";
import { CreateLintConfig } from "../LintConfig.ts";
import type { CheckMessage } from "./CheckMessage.ts";
import type { ILintCase } from "./ILintCase.ts";

/** The folder of the renderer, whose compiler options the test folders take. */
export const RendererFolder = Path.resolve(Path.dirname(fileURLToPath(import.meta.url)), "..", "..");

/** The severity of a rule and its messages that fail the build. */
export const ErrorSeverity = 2;

/** The folder of the packages, which holds the types of React. */
const _packages = "node_modules";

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
    return readFileSync(Path.resolve(RendererFolder, "..", ".editorconfig"), "utf8");
}

/** Writes the text to the file at the path in the folder, and makes the folders on the path. */
export function WriteFile(folder: string, filePath: string, text: string): void {
    const target = Path.resolve(folder, filePath);
    mkdirSync(Path.dirname(target), { recursive: true });
    writeFileSync(target, text, "utf8");
}

/** The tsconfig.json of a test folder, which takes the compiler options of the renderer but its type packages. */
function TestConfig(): string {
    const renderer = JSON.stringify(Path.resolve(RendererFolder, "tsconfig.json"));
    const options = "\"compilerOptions\": { \"rootDir\": \".\", \"types\": [] }";
    return `{ "extends": ${renderer}, ${options}, "include": ["**/*.ts", "**/*.tsx"] }`;
}

/**
 * Makes a test folder with the files, the .editorconfig of the repo and the compiler options and the packages of the
 * renderer, runs the action on it and deletes the folder after the action, also when the action fails.
 */
export async function InFolder<Result>(files: readonly ILintCase[],
    action: (folder: string) => Promise<Result>): Promise<Result> {
    const folder = realpathSync.native(mkdtempSync(Path.join(tmpdir(), "typescript-rules-")));

    try {
        WriteFile(folder, ".editorconfig", RepoEditorConfig());
        WriteFile(folder, "package.json", "{ \"type\": \"module\" }");
        WriteFile(folder, "tsconfig.json", TestConfig());
        symlinkSync(Path.resolve(RendererFolder, _packages), Path.resolve(folder, _packages), "junction");
        files.forEach(file => {
            WriteFile(folder, file.Path, file.Text);
        });
        return await action(folder);
    } finally {
        rmSync(folder, { recursive: true, force: true });
    }
}

/** The linter with the lint configuration of the project for the files in the folder. */
export function NewLinter(folder: string): ESLint {
    return new ESLint({ cwd: folder, overrideConfigFile: true, overrideConfig: CreateLintConfig(folder) });
}

/** Lints the files at the paths in the folder and gives the messages of each path. */
export async function LintFolder(folder: string,
    filePaths: readonly string[]): Promise<ReadonlyMap<string, readonly Linter.LintMessage[]>> {
    const results = await NewLinter(folder).lintFiles([...filePaths]);
    return new Map(results.map(result => [RelativePath(folder, result.filePath), result.messages] as const));
}

/** The path of the file relative to the folder, with forward slashes. */
function RelativePath(folder: string, filePath: string): string {
    return Path.relative(folder, filePath).replaceAll("\\", "/");
}

/** The lint message as a message of a check: its rule and line, such as editorconfig/indent:3, and its text. */
function Described(message: Linter.LintMessage): CheckMessage {
    return [`${message.ruleId ?? _inlineConfig}:${String(message.line)}`, message.message];
}

/** Tests that each case gets exactly the messages it expects from the check that gives each case its messages. */
export async function TestExpected(cases: readonly ILintCase[],
    messagesOf: (lintCase: ILintCase) => readonly CheckMessage[]): Promise<void> {
    for (const lintCase of cases) {
        await Test(lintCase.Path, () => {
            const messages = messagesOf(lintCase);
            const details = messages.map(([described, detail]) => `${described} ${detail}`).join("\n");
            Assert.deepStrictEqual(messages.map(([described]) => described).sort(), [...lintCase.Expected].sort(),
                details);
        });
    }
}

/** Lints the cases in a new test folder and tests that each file gets exactly the messages it expects. */
export async function TestCases(cases: readonly ILintCase[]): Promise<void> {
    await InFolder(cases, async folder => {
        const messagesByPath = await LintFolder(folder, cases.map(lintCase => lintCase.Path));
        await TestExpected(cases, lintCase => (messagesByPath.get(lintCase.Path) ?? []).map(Described));
    });
}