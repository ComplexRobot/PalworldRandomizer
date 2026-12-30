import { BeforeDeadline } from "../../test-report/Deadline.ts";
import { ReportPart } from "../../test-report/ReportPart.ts";
import type { IClosable } from "./IClosable.ts";
import { InWords } from "./InWords.ts";
import type { IPartPlan } from "./IPartPlan.ts";
import { LateFailures } from "./LateFailures.ts";
import { Limits } from "./Limits.ts";
import { PartRun } from "./PartRun.ts";

/** Runs the part of the name by the plan, reports it by the deadline of the report, and closes the machine. */
export async function ReportRun<Machine extends IClosable, Check>(part: string,
    plan: IPartPlan<Machine, Check>): Promise<void> {
    const late = new LateFailures();
    late.Watch();
    const run = new PartRun(plan, late);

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