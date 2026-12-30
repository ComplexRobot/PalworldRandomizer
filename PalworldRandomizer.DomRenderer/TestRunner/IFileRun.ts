import type { ITestResult } from "./ITestResult.ts";

/** One run of a test file. */
export interface IFileRun {
    /** The tests that ended, in their order. */
    readonly Results: readonly ITestResult[];

    /** Why the file failed beside its tests, such as a crash or a file without a test, or null when it did not. */
    readonly Failure: string | null;
}