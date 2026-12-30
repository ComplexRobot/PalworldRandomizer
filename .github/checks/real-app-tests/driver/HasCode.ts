/** What Node.js says of a file that the system does not let go because a process still uses it. */
export const HeldCodes: readonly string[] = ["EACCES", "EBUSY", "ENOTEMPTY", "EPERM", "ETXTBSY"];

/** Whether the error is one of the system with one of the codes. */
export function HasCode(error: unknown, ...codes: readonly string[]): boolean {
    return error instanceof Error && "code" in error && codes.some(code => code === error.code);
}