import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import type { IMessage } from "./IMessage.js";

/** Tells the user that the app's process ended by itself, and what to do. */
export function ShowEnd(message: IMessage, end: TerminatedPayload): void {
    message.Show("Palworld Randomizer stopped", "The part of the app that works on the game files ended with the exit "
    + `code ${String(end.code ?? end.signal)}. Start Palworld Randomizer again.`);
}