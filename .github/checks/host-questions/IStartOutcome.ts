import type { HostReport } from "./HostReport.ts";

/** What one start of the app brought. */
export interface IStartOutcome {
    /** What both hosts answered, or why they did not. */
    readonly Report: HostReport | string;

    /** What went wrong after the answers or beside them, such as an app that ended with an error code. */
    readonly Late: readonly string[];

    /** The entries of the error log after the end, without their times. */
    readonly Entries: readonly string[];
}