import Assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import Path from "node:path";
import Test from "node:test";
import { JsonValue } from "../../Notices/JsonValue.ts";
import { KnipConfigOf } from "../KnipConfig.ts";
import type { CheckMessage } from "./CheckMessage.ts";
import type { ILintCase } from "./ILintCase.ts";
import { Case, InFolder, TestCases, TestExpected, WriteFile } from "./LintFolder.ts";

/** The result of a run of knip: its exit status and what it wrote. */
interface IKnipRun {
    /** The exit status of knip, or null when it did not exit. */
    readonly Status: number | null;

    /** What knip wrote to the standard output. */
    readonly Output: string;

    /** What knip wrote to the standard error. */
    readonly Errors: string;
}

/** The reporter of knip that writes the issues as json, which the cases read. */
const _jsonReporter = "json";

/** The reporter of knip that the check step uses, which also writes the configuration hints that fail knip. */
const _textReporter = "symbols";

/** The script that runs knip. */
const _knip = Path.resolve(Path.dirname(createRequire(import.meta.url).resolve("knip")), "..", "bin", "knip.js");

/** The modules of a project with two entry points and a module that none reaches, each with what knip must report. */
const _modules: readonly ILintCase[] = [
    Case("Entry.ts", [],
        "import { Used } from \"./Library.ts\";",
        "",
        "/** The value that the library gives, plus one. */",
        "export function UsedPlusOne(): number {",
        "    return Used + 1;",
        "}"),
    Case("Library.ts", [],
        "/** The value that the entry point imports. */",
        "export const Used = 1;"),
    Case("Orphan.ts", ["files"],
        "/** The value of a module that no entry point reaches. */",
        "export const Orphan = 3;"),
    Case("OrphanView.tsx", ["files"],
        "import type { ReactNode } from \"react\";",
        "",
        "/** A component that no entry point reaches. */",
        "export function OrphanView(): ReactNode {",
        "    return <hr />;",
        "}"),
    Case("TypeUser.ts", [],
        "import type { IShape } from \"./TypeOnly.ts\";",
        "",
        "/** The area of the shape. */",
        "export function AreaOf(shape: IShape): number {",
        "    return shape.Area;",
        "}"),
    Case("TypeOnly.ts", [],
        "/** A shape with an area. */",
        "export interface IShape {",
        "    /** The area of the shape. */",
        "    readonly Area: number;",
        "}"),
];

/** The types of issues that the cases read from the report of knip. */
const _issueTypes: readonly string[] = ["files", "exports", "types", "dependencies", "devDependencies"];

/**
 * A project with an entry point, a library of which the entry point uses one function and one type, and four packages.
 * The library imports yaml, the configuration names spdx-license-list as used, and nothing uses nanotar and jiti.
 */
const _usedInPart: readonly ILintCase[] = [
    Case("package.json", ["dependencies", "devDependencies"],
        "{",
        "    \"type\": \"module\",",
        "    \"dependencies\": { \"nanotar\": \"0.3.0\", \"yaml\": \"2.9.1\" },",
        "    \"devDependencies\": { \"jiti\": \"2.7.0\", \"spdx-license-list\": \"6.12.0\" }",
        "}"),
    Case("Entry.ts", [],
        "import { type ISpan, LengthOf } from \"./Library.ts\";",
        "",
        "/** The length of a span from zero. */",
        "export function LengthTo(span: ISpan): number {",
        "    return LengthOf(span);",
        "}"),
    Case("Library.ts", ["exports", "exports", "types"],
        "import { stringify } from \"yaml\";",
        "",
        "/** A span with an end. */",
        "export interface ISpan {",
        "    /** The end of the span. */",
        "    readonly End: number;",
        "}",
        "",
        "/** A type that nothing uses. */",
        "export type Unused = string;",
        "",
        "/** A value that nothing uses. */",
        "export const Spare = 4;",
        "",
        "/** A function that only this module uses. */",
        "export function TextOf(span: ISpan): string {",
        "    return stringify(span);",
        "}",
        "",
        "/** The length of the text of the span. */",
        "export function LengthOf(span: ISpan): number {",
        "    return TextOf(span).length;",
        "}"),
];

/** The entry points of the project of the modules. */
const _entryPoints: readonly string[] = ["Entry.ts", "TypeUser.ts"];

/**
 * The files of the rules of the project: module state, which eslint-plugin-functional checks and a rule of the project
 * narrows, and import cycles, which eslint-plugin-import-x checks through type-only imports. It does not follow an
 * import type node, which consistent-type-imports of typescript-eslint fails instead.
 */
const _cases: readonly ILintCase[] = [
    Case("StateLet.ts", ["functional/no-let:2"],
        "/** How many times the counter ran. */",
        "let _runs = 0;",
        "",
        "/** Counts one more run and gives the count. */",
        "export function CountRun(): number {",
        "    _runs += 1;",
        "    return _runs;",
        "}"),
    Case("StateMap.ts", ["palworld/no-module-state:2"],
        "/** The lengths of the texts already measured. */",
        "const _lengths = new Map<string, number>();",
        "",
        "/** The length of the text, measured once. */",
        "export function LengthOf(text: string): number {",
        "    const known = _lengths.get(text);",
        "",
        "    if (known !== undefined) {",
        "        return known;",
        "    }",
        "",
        "    _lengths.set(text, text.length);",
        "    return text.length;",
        "}"),
    Case("StateStatic.ts", ["palworld/no-module-state:4"],
        "/** A store of names. */",
        "export class StateStatic {",
        "    /** The names stored so far. */",
        "    private static readonly _names: string[] = [];",
        "",
        "    /** Stores the name and gives how many names the store holds. */",
        "    public Store(name: string): number {",
        "        StateStatic._names.push(name);",
        "        return StateStatic._names.length;",
        "    }",
        "}"),
    Case("StatePattern.ts", [],
        "/** The digits of a text. */",
        "const _digits = /\\d+/;",
        "",
        "/** Whether the text holds a digit. */",
        "export function HasDigit(text: string): boolean {",
        "    return _digits.test(text);",
        "}"),
    Case("StateGlobalPattern.ts", ["palworld/no-module-state:2"],
        "/** The words of a text, found one after another. */",
        "const _words = /\\w+/g;",
        "",
        "/** The next word of the text after the last one found. */",
        "export function NextWord(text: string): string | undefined {",
        "    return _words.exec(text)?.[0];",
        "}"),
    Case("StateSatisfies.ts", ["palworld/no-module-state:5"],
        "/** The width of each side, checked as a record of numbers. */",
        "const _widths = { Left: 1, Right: 2 } as const satisfies Readonly<Record<string, number>>;",
        "",
        "/** The height of each side, checked as a record of numbers but writable. */",
        "const _heights = { Left: 3, Right: 4 } satisfies Readonly<Record<string, number>>;",
        "",
        "/** The area of the side, its width times its height. */",
        "export function AreaOf(side: \"Left\" | \"Right\"): number {",
        "    return _widths[side] * _heights[side];",
        "}"),
    Case("StateControl.ts", [],
        "/** The names of the sides. */",
        "const _sides: readonly string[] = [\"left\", \"right\"];",
        "",
        "/** The most sides that a caller reads. */",
        "const _sideLimit = 2;",
        "",
        "/** The sign of each side, by its name. */",
        "const _signs: ReadonlyMap<string, number> = new Map([[\"left\", -1], [\"right\", 1]]);",
        "",
        "/** The names of the sides, up to the limit. */",
        "export function Sides(): readonly string[] {",
        "    return _sides.slice(0, _sideLimit);",
        "}",
        "",
        "/** The sign of the side, or zero for another name. */",
        "export function SideSign(side: string): number {",
        "    return _signs.get(side) ?? 0;",
        "}"),
    Case("IFirst.ts", ["import-x/no-cycle:1"],
        "import type { ISecond } from \"./ISecond.ts\";",
        "",
        "/** The first of two linked records. */",
        "export interface IFirst {",
        "    /** The second record. */",
        "    readonly Second: ISecond | null;",
        "}"),
    Case("ISecond.ts", ["import-x/no-cycle:1"],
        "import type { IFirst } from \"./IFirst.ts\";",
        "",
        "/** The second of two linked records. */",
        "export interface ISecond {",
        "    /** The first record. */",
        "    readonly First: IFirst | null;",
        "}"),
    Case("INodeFirst.ts", ["@typescript-eslint/consistent-type-imports:4"],
        "/** The first of two linked records, which names the second through an import type node. */",
        "export interface INodeFirst {",
        "    /** The second record. */",
        "    readonly Second: import(\"./INodeSecond.ts\").INodeSecond | null;",
        "}"),
    Case("INodeSecond.ts", [],
        "import type { INodeFirst } from \"./INodeFirst.ts\";",
        "",
        "/** The second of two linked records. */",
        "export interface INodeSecond {",
        "    /** The first record. */",
        "    readonly First: INodeFirst | null;",
        "}"),
];

/** Runs knip on the folder with the entry points, the packages that count as used and the reporter of the name. */
function RunKnip(folder: string, entryPoints: readonly string[], usedPackages: readonly string[],
    reporter: string): IKnipRun {
    WriteFile(folder, "knip.json", JSON.stringify(KnipConfigOf(entryPoints, usedPackages)));
    const run = spawnSync(process.execPath, [_knip, "--directory", folder, "--reporter", reporter],
        { encoding: "utf8" });
    return { Status: run.status, Output: run.stdout, Errors: run.stderr };
}

/** The issues that the json report of knip gives the file at the path, by their types. */
function IssuesOf(run: IKnipRun, filePath: string): readonly CheckMessage[] {
    const report = JsonValue.Parse("The report of knip", run.Output);
    const entry = report.Field("issues").Items().find(candidate => candidate.Field("file").Text() === filePath);
    return _issueTypes.flatMap(type => (entry?.Field(type).Items() ?? [])
        .map(issue => [type, issue.Field("name").Text()] as const));
}

await TestCases(_cases);
await InFolder(_modules, async folder => {
    const run = RunKnip(folder, _entryPoints, [], _jsonReporter);
    await TestExpected(_modules, moduleCase => IssuesOf(run, moduleCase.Path));
    await Test("An entry point that matches no file fails knip", () => {
        const every = [..._entryPoints, "Orphan.ts", "OrphanView.tsx"];
        WriteFile(folder, "Orphan.ts", "");
        Assert.strictEqual(RunKnip(folder, every, [], _textReporter).Status, 0);
        const missing = RunKnip(folder, [...every, "Missing.ts"], [], _textReporter);
        Assert.notStrictEqual(missing.Status, 0, missing.Output);
        Assert.ok(`${missing.Output}${missing.Errors}`.includes("Missing.ts"), `${missing.Output}${missing.Errors}`);
    });
});
await InFolder(_usedInPart, async folder => {
    const run = RunKnip(folder, ["Entry.ts"], ["spdx-license-list"], _jsonReporter);
    await TestExpected(_usedInPart, projectCase => IssuesOf(run, projectCase.Path));
    await Test("A package that counts as used although a module imports it fails knip", () => {
        const packages = ["jiti", "nanotar", "spdx-license-list"];
        const redundant = RunKnip(folder, ["Entry.ts", "Library.ts"], [...packages, "yaml"], _textReporter);
        Assert.strictEqual(RunKnip(folder, ["Entry.ts", "Library.ts"], packages, _textReporter).Status, 0);
        Assert.notStrictEqual(redundant.Status, 0, redundant.Output);
        Assert.ok(`${redundant.Output}${redundant.Errors}`.includes("yaml"), `${redundant.Output}${redundant.Errors}`);
    });
});