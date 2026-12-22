import Assert from "node:assert/strict";
import Path from "node:path";
import Test from "node:test";
import ts from "typescript";
import type { ILintCase } from "./ILintCase.ts";
import { Case, InFolder } from "./LintFolder.ts";

/** The modules that the compiler must accept, or reject with the error codes that their expected messages give. */
const _cases: readonly ILintCase[] = [
    Case("Clean.ts", [], "export function Same(value: number): number {", "    return value;", "}"),
    Case("ImplicitAny.ts", ["7006"], "export function Same(value) {", "    return value;", "}"),
    Case("NullCheck.ts", ["2322"], "export const Name: string = null;"),
    Case("IndexedAccess.ts", ["2322"], "export function First(values: readonly number[]): number {",
        "    const first: number = values[0];", "    return first;", "}"),
    Case("ExactOptional.ts", ["2375"], "interface IOptional {", "    readonly Value?: number;", "}",
        "export const Empty: IOptional = { Value: undefined };"),
    Case("UnknownCatch.ts", ["18046"], "export function MessageOf(text: string): string {", "    try {",
        "        JSON.parse(text);", "        return \"\";", "    } catch (error) {", "        return error.message;",
        "    }", "}"),
    Case("CleanView.tsx", [], "import type { ReactNode } from \"react\";", "export function Line(): ReactNode {",
        "    return <hr />;", "}"),
    Case("WrongProperty.tsx", ["2322"], "import type { ReactNode } from \"react\";",
        "export function Input(): ReactNode {", "    return <input tabIndex=\"first\" />;", "}"),
];

/** The program that the compiler builds from the tsconfig.json of the folder. */
function CompiledProgram(folder: string): ts.Program {
    const read = ts.readConfigFile(Path.join(folder, "tsconfig.json"), filePath => ts.sys.readFile(filePath));
    const parsed = ts.parseJsonConfigFileContent(read.config, ts.sys, folder);
    return ts.createProgram(parsed.fileNames, parsed.options);
}

await InFolder(_cases, async folder => {
    const program = CompiledProgram(folder);

    for (const compilerCase of _cases) {
        await Test(compilerCase.Path, () => {
            const file = program.getSourceFile(Path.join(folder, compilerCase.Path));
            Assert.ok(file !== undefined);
            const diagnostics = [...program.getSyntacticDiagnostics(file), ...program.getSemanticDiagnostics(file)];
            const texts = diagnostics.map(diagnostic => ts.flattenDiagnosticMessageText(diagnostic.messageText, "\n"));
            Assert.deepStrictEqual(diagnostics.map(diagnostic => String(diagnostic.code)), compilerCase.Expected,
                texts.join("\n"));
        });
    }
});