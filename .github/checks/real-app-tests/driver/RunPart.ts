import Path from "node:path";
import { CheckRunner } from "./CheckRunner.ts";
import type { ICheck } from "./ICheck.ts";
import type { IMachine } from "./IMachine.ts";
import { ReportRun } from "./ReportRun.ts";

/** The most starts of the app for the first tries of a part. Each takes one to three seconds. */
const _startLimit = 40;

/** Runs the checks of the part on the machine with the native tools, reports them, and closes the machine. */
export async function RunPart(part: string, machine: IMachine, tools: string,
    checks: readonly ICheck[]): Promise<void> {
    await ReportRun(part, async late => {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"), late);
        const results = await runner.Run(checks);
        return { Checks: results, Starts: runner.StartCount, StartLimit: _startLimit,
            RepeatedInputs: runner.RepeatedInputs };
    }, () => {
        machine.Close();
    });
}