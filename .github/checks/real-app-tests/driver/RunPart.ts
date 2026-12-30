import Path from "node:path";
import { BeforeDeadline } from "../../test-report/Deadline.ts";
import { ReportPart } from "../../test-report/ReportPart.ts";
import type { ICheck } from "./ICheck.ts";
import type { IMachine } from "./IMachine.ts";
import { InWords } from "./InWords.ts";
import { LateFailures } from "./LateFailures.ts";
import { Limits } from "./Limits.ts";
import { PartRun } from "./PartRun.ts";

/**
 * Runs the checks of the part on the machine that open gives, with the native tools, and reports them, at the latest at
 * the deadline of the report. Closes the machine.
 */
export async function RunPart(part: string, open: () => Promise<IMachine>, tools: string,
    checks: readonly ICheck[]): Promise<void> {
    const late = new LateFailures();
    late.Watch();
    const run = new PartRun(open, Path.resolve(tools, "files"), checks, late);

    try {
        await BeforeDeadline(run.Run());
    } catch (error: unknown) {
        late.AddFromProgram(InWords(error));
    }

    run.Stop();

    try {
        ReportPart(run.Report(part));
    } catch (error: unknown) {
        console.error(InWords(error));
        process.exitCode = 1;
    } finally {
        run.Close();
        // The timer alone does not keep the program alive, but what a check left open does.
        setTimeout(() => {
            late.AddAfterReport("The test program did not end, because a check left something open.");
            process.exit(1);
        }, Limits.Load).unref();
    }
}