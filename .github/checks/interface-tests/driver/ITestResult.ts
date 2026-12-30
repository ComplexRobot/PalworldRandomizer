import type { ICheckResult } from "../../test-report/ICheckResult.ts";

/** What became of one test. */
export interface ITestResult extends ICheckResult {
    /** The milliseconds of the first try. */
    readonly Time: number;

    /** How often the first try started the app. */
    readonly Starts: number;
}