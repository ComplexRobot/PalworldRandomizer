import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { EndText } from "./AppEnd.ts";

/** The error of a start of the app's program that ended before its first line. */
export class EarlyEndError extends Error {
    /** Tells how the program ended. */
    public constructor(end: TerminatedPayload) {
        super(EndText(end, ""));
    }
}