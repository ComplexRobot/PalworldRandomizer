import Path from "node:path";
import { CheckRunner } from "./CheckRunner.ts";
import type { ICheck } from "./ICheck.ts";
import type { IMachine } from "./IMachine.ts";
import { ReportRun } from "./ReportRun.ts";

/** The most starts of the app for the first tries of a part. Each takes one to three seconds. */
const _startLimit = 40;

/**
 * Runs the checks of the part on the machine that open gives, with the made-up files in the folder of the tools, and
 * reports them.
 */
export async function RunPart(part: string, open: () => Promise<IMachine>, tools: string,
    checks: readonly ICheck[]): Promise<void> {
    await ReportRun(part, { Checks: checks, StartLimit: _startLimit, Open: open,
        RunnerOn: (machine, late) => new CheckRunner(machine, Path.resolve(tools, "files"), late) });
}