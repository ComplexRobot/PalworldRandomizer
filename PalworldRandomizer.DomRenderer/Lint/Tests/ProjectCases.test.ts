import Assert from "node:assert/strict";
import Test from "node:test";
import { Case, CreateFolder, DeleteFolder, type ILintCase, LintFolder, TestCases } from "./LintFolder.ts";

/** The modules of a project with two entry points, a module that none reaches and an export that none imports. */
const _cases: readonly ILintCase[] = [
    Case("Entry.ts", [],
        "import { Used } from \"./Library.ts\";",
        "",
        "/** The value that the library gives, plus one. */",
        "export function UsedPlusOne(): number {",
        "    return Used + 1;",
        "}"),
    Case("Library.ts", ["palworld/no-unused-modules:5"],
        "/** The value that the entry point imports. */",
        "export const Used = 1;",
        "",
        "/** The value that no module imports. */",
        "export const Unused = 2;"),
    Case("Orphan.ts", ["palworld/no-unused-modules:2"],
        "/** The value of a module that no entry point reaches. */",
        "export const Orphan = 3;"),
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

await TestCases(_cases, ["Entry.ts", "TypeUser.ts"], []);

const _folder = CreateFolder(_cases);

try {
    await Test("An entry point that is not a module of the program stops the lint", async () => {
        await Assert.rejects(LintFolder(_folder, ["Entry.ts"], ["Entry.ts", "Missing.ts"], []),
            (error: unknown) => error instanceof Error && error.message.includes("Missing.ts"));
    });
    await Test("A stand-in that is not a declaration file of the program stops the lint", async () => {
        await Assert.rejects(LintFolder(_folder, ["Entry.ts"], ["Entry.ts", "TypeUser.ts"], ["TypeOnly.ts"]),
            (error: unknown) => error instanceof Error && error.message.includes("TypeOnly.ts"));
    });
} finally {
    DeleteFolder(_folder);
}