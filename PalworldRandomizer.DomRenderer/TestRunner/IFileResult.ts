import type { IFileRun } from "./IFileRun.ts";

/** What became of one test file. */
export interface IFileResult extends IFileRun {
    /** The path of the file from the folder of the renderer. */
    readonly File: string;
}