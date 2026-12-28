/** The error for a file that cannot be read. */
export function Unreadable(fileName: string, cause: unknown): Error {
    return new Error(`${fileName} could not be read. ${String(cause)}`, { cause });
}