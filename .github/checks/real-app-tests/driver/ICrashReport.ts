/** A file that a system wrote about a crashed process. */
export interface ICrashReport {
    /** The path of the file. */
    readonly File: string;

    /**
     * The number of the process, null for a part of the web view of a user whose folder holds the file, or "Unknown"
     * when the file names no process.
     */
    readonly Process: number | "Unknown" | null;
}