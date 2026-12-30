import type { IFileResult } from "./IFileResult.ts";
import type { ITestResult } from "./ITestResult.ts";

/** Whether the value says why something failed, with null for something that did not. */
export function HasFailure(value: unknown): value is Pick<ITestResult, "Failure"> {
    return typeof value === "object" && value !== null && "Failure" in value
        && (value.Failure === null || typeof value.Failure === "string");
}

/** Whether the value tells what became of a test. */
export function IsTestResult(value: unknown): value is ITestResult {
    return HasFailure(value) && "Name" in value && typeof value.Name === "string";
}

/** Whether the value tells what became of a test file. */
export function IsFileResult(value: unknown): value is IFileResult {
    return HasFailure(value) && "File" in value && typeof value.File === "string" && "Results" in value
        && Array.isArray(value.Results) && value.Results.every(IsTestResult);
}