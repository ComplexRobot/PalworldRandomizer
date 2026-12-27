import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";

/** The app's .NET program in a process that its launcher started. */
export interface IAppProgram {
    /** The .NET with which the process started. */
    readonly DotNet: IDotNetCandidate;

    /** Whether the program wrote its first line, rather than ending before. */
    readonly HasAnswered: boolean;

    /** Settles with how the process ended. */
    readonly Ended: Promise<TerminatedPayload>;

    /**
     * Writes the line to the standard input of the program, after the lines before it. Settles once the system took it,
     * also when the program ended, which Ended tells. Fails for any other reason.
     */
    readonly Write: (line: string) => Promise<void>;
}