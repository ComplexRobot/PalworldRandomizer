import type { ICheckResult } from "../test-report/ICheckResult.ts";
import { ReportPart } from "../test-report/ReportPart.ts";

/** Reports the checks of the logic in the language, which start neither a page nor the app. */
export function ReportLogic(language: string, checks: readonly ICheckResult[]): void {
    ReportPart({
        Part: `${language} tests on ${process.platform}`, Checks: checks, Starts: 0, StartLimit: 0, RepeatedInputs: 0,
    });
}