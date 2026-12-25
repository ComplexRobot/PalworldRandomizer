import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import { ErrorText } from "../Renderer/ErrorText.ts";
import type { LocalizedText } from "../UI/Texts/LocalizedText.ts";
import { TextOf, TextWith } from "../UI/Texts/Texts.ts";
import type { IToastCommands } from "../UI/Toasts/IToastCommands.ts";
import type { IMessage } from "./IMessage.js";

/** How a process ended. */
interface IProcessEnd {
    /** What the error log says before the number. */
    readonly Words: string;

    /** The name of the text that tells it the user, with a place for the number. */
    readonly TextName: string;

    /** The signal that ended the process, or its exit code. */
    readonly Number: string;
}

/** How the process ended: by a signal, or by itself with an exit code. */
function EndOf(end: TerminatedPayload): IProcessEnd {
    return end.signal === null
        ? { Words: "ended with the exit code", TextName: "ProgramEndedCodeText", Number: String(end.code) }
        : { Words: "was ended by the signal", TextName: "ProgramEndedSignalText", Number: String(end.signal) };
}

/** What the error log says about a process that ended by itself: how it ended, and all of its standard error. */
export function EndText(end: TerminatedPayload, written: string): string {
    const { Words: words, Number: number } = EndOf(end);
    return `The .NET program of the app ${words} ${number}.\n${written}`.trimEnd();
}

/** Tells the user in a toast that stays what the app cannot do without its process, what to do, and the cause. */
export function ShowProgramFault(toasts: IToastCommands, cause: LocalizedText): void {
    toasts.Show({
        Title: texts => TextOf(texts, "ProgramFaultTitle"),
        Text: texts => TextWith(texts, "ProgramFaultText", cause(texts)),
        Important: true,
    });
}

/** Tells the user in a toast that the app's process ended by itself, how it did, and what to do. */
export function ShowEnd(toasts: IToastCommands, end: TerminatedPayload): void {
    const { TextName: name, Number: number } = EndOf(end);
    ShowProgramFault(toasts, texts => TextWith(texts, name, number));
}

/** Tells the user that the app did not start, and the error that kept it from that. */
export function ShowFailedStart(message: IMessage, error: unknown): void {
    message.Show(texts => TextOf(texts, "AppNotStartedTitle"), () => ErrorText(error));
}