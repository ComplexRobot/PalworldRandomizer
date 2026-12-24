/** A write that failed because the disk is full. */
export class FullDiskError extends Error {
    /** Takes the error that tells the details. */
    public constructor(cause: unknown) {
        super(`The disk is full. ${String(cause)}`, { cause });
    }
}