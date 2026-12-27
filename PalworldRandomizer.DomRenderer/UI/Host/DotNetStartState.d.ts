import type { DotNetStartFailure } from "./DotNetStartFailure.js";

/** How far the start of .NET in the page is. */
export type DotNetStartState = {
    /** The page loads and starts .NET. */
    readonly Kind: "Starting";
} | {
    /** .NET runs. */
    readonly Kind: "Running";
} | {
    /** .NET did not start. The page does not try again, but .NET can still run when the error did not end its start. */
    readonly Kind: "Failed";

    /** Why it did not start. */
    readonly Reason: DotNetStartFailure;
};