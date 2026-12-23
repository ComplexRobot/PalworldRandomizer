import type { TerminatedPayload } from "@tauri-apps/plugin-shell";

/** The app's .NET program in a process that found its .NET. */
export interface IAppProgram {
    /** The folder of the .NET on which the process runs, or null for one that its launcher found. */
    readonly DotNetFolder: string | null;

    /** Settles with how the process ended. */
    readonly Ended: Promise<TerminatedPayload>;

    /** Writes the line to the standard input of the process. */
    WriteLine(line: string): Promise<void>;
}