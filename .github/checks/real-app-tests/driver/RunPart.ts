import Path from "node:path";
import { ReportPart } from "../../test-report/ReportPart.ts";
import { CheckRunner } from "./CheckRunner.ts";
import type { ICheck } from "./ICheck.ts";
import type { IMachine } from "./IMachine.ts";
import { InWords } from "./InWords.ts";
import { LateFailures } from "./LateFailures.ts";
import { Limits } from "./Limits.ts";

/** The most starts of the app for the first tries of a part. Each takes one to three seconds. */
const _startLimit = 40;

/** Runs the checks of the part on the machine with the native tools, reports them, and closes the machine. */
export async function RunPart(part: string, machine: IMachine, tools: string,
    checks: readonly ICheck[]): Promise<void> {
    const late = new LateFailures();
    late.Watch();

    try {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"), late);
        const results = await runner.Run(checks);
        ReportPart({ Part: part, Checks: [...results, ...late.Take()], Starts: runner.StartCount,
            StartLimit: _startLimit, RepeatedInputs: runner.RepeatedInputs });
    } catch (error: unknown) {
        console.error(InWords(error));
        process.exitCode = 1;
    } finally {
        machine.Close();
        // The timer alone does not keep the program alive, but what a check left open does.
        setTimeout(() => {
            console.error("The test program did not end, because a check left something open.");
            process.exit(1);
        }, Limits.Load).unref();
    }
}