/** A file that a system wrote about a crashed process. */
export interface ICrashReport {
    /** The path of the file. */
    readonly File: string;

    /** The number of the process, or null for a part of the web view of a user whose folder holds the file. */
    readonly Process: number | null;
}