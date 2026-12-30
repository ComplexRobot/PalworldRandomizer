/** The error with its stack, for a failure. */
export function TextOfError(error: unknown): string {
    return error instanceof Error ? error.stack ?? error.message : String(error);
}