import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import type { IMessage } from "./IMessage.js";

/** The code with which the process ended, or the number of the signal that ended it. */
function ExitCode(end: TerminatedPayload): string {
    return String(end.code ?? end.signal);
}

/** What the error log says about a process that ended by itself: its exit code and all of its standard error. */
export function EndText(end: TerminatedPayload, written: string): string {
    return `The .NET program of the app ended with the exit code ${ExitCode(end)}.\n${written}`.trimEnd();
}

/** Tells the user that the app's process ended by itself, and what to do. */
export function ShowEnd(message: IMessage, end: TerminatedPayload): void {
    message.Show("Palworld Randomizer stopped", "The part of the app that works on the game files ended with the exit "
    + `code ${ExitCode(end)}. Start Palworld Randomizer again.`);
}