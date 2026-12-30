import type { IPartReport } from "../../test-report/IPartReport.ts";
import { ReportPart } from "../../test-report/ReportPart.ts";
import { InWords } from "./InWords.ts";
import { LateFailures } from "./LateFailures.ts";
import { Limits } from "./Limits.ts";

/**
 * Runs the function that runs the checks of the part, reports what it gives, and then closes what the checks used. Each
 * failure on the way makes the test program end with an error.
 */
export async function ReportRun(part: string, run: (late: LateFailures) => Promise<Omit<IPartReport, "Part">>,
    close: () => void): Promise<void> {
    const late = new LateFailures();
    late.Watch();

    try {
        const { Checks: checks, ...counts } = await run(late);
        ReportPart({ Part: part, Checks: [...checks, ...late.Take()], ...counts });
    } catch (error: unknown) {
        console.error(InWords(error));
        process.exitCode = 1;
    } finally {
        close();
        // The timer alone does not keep the program alive, but what a check left open does.
        setTimeout(() => {
            console.error("The test program did not end, because a check left something open.");
            process.exit(1);
        }, Limits.Load).unref();
    }
}