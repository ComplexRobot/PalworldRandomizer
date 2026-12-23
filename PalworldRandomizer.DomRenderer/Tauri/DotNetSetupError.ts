import type { DotNetFailure } from "../UI/Host/DotNetFailure.js";

/** An installation of .NET that failed for a reason that may be gone at the next try. */
export class DotNetSetupError extends Error {
    /** Why it failed. */
    public readonly Reason: DotNetFailure;

    /** Takes the reason, and the error or the text that tells the details. */
    public constructor(reason: DotNetFailure, details: unknown) {
        super(`.NET could not be installed (${reason}): ${String(details)}`, { cause: details });
        this.Reason = reason;
    }
}