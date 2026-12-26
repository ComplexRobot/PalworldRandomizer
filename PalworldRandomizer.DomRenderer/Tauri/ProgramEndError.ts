import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { EndText } from "./AppEnd.ts";

/** The error of the app's program that ended by itself, which StartProgram logs. */
export class ProgramEndError extends Error {
    /** How the program ended. */
    public readonly End: TerminatedPayload;

    /** Tells how the program ended. */
    public constructor(end: TerminatedPayload) {
        super(EndText(end, ""));
        this.End = end;
    }
}