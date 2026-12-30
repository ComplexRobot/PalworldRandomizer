/** The error with its causes in words. */
export function InWords(error: unknown): string {
    const cause = error instanceof Error && error.cause !== undefined ? `\nbecause ${InWords(error.cause)}` : "";
    return `${error instanceof Error ? error.message : String(error)}${cause}`;
}