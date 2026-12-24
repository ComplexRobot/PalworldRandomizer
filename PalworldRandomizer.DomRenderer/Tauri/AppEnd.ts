import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { TextOf, type Texts } from "../UI/Texts/Texts.ts";
import type { IMessage } from "./IMessage.js";

/** What the error log says about how the process ended: the signal that ended it, or its exit code. */
function EndOf(end: TerminatedPayload): string {
    return end.signal === null ? `ended with the exit code ${String(end.code)}`
        : `was ended by the signal ${String(end.signal)}`;
}

/** What the error log says about a process that ended by itself: how it ended, and all of its standard error. */
export function EndText(end: TerminatedPayload, written: string): string {
    return `The .NET program of the app ${EndOf(end)}.\n${written}`.trimEnd();
}

/** What the user reads about how the process ended. */
function StopText(texts: Texts, end: TerminatedPayload): string {
    return end.signal === null ? TextOf(texts, "AppStoppedCodeText").replace("{0}", String(end.code))
        : TextOf(texts, "AppStoppedSignalText").replace("{0}", String(end.signal));
}

/** Tells the user that the app's process ended by itself, how it did, and what to do. */
export function ShowEnd(message: IMessage, end: TerminatedPayload): void {
    message.Show(texts => TextOf(texts, "AppStoppedTitle"),
        texts => `${StopText(texts, end)} ${TextOf(texts, "AppStoppedHelpText")}`);
}

/** Tells the user that the app did not start, and the error that kept it from that. */
export function ShowFailedStart(message: IMessage, error: unknown): void {
    message.Show(texts => TextOf(texts, "AppNotStartedTitle"), () => ErrorText(error));
}