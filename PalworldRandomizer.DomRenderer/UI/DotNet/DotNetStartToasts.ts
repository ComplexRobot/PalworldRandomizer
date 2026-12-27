import { MillisecondsPerSecond } from "../../Renderer/MillisecondsPerSecond.ts";
import type { DotNetStartFailure } from "../Host/DotNetStartFailure.js";
import type { IDotNetStart } from "../Host/IDotNetStart.js";
import { TextOf } from "../Texts/Texts.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { IToastContent } from "../Toasts/IToastContent.ts";

/** The seconds after which a start of .NET that has not ended takes too long. */
const _startSeconds = 60;

/** What the toast says about a start that takes too long. */
const _lateContent: IToastContent = {
    Title: texts => TextOf(texts, "DotNetLateTitle"),
    Text: texts => TextOf(texts, "DotNetLateText"),
    Important: true,
};

/** What the toast says about a failed start. */
function FailureContent(reason: DotNetStartFailure): IToastContent {
    return {
        Title: texts => TextOf(texts, "DotNetMissingTitle"),
        Text: texts => TextOf(texts, `DotNet${reason}Text`),
        Important: true,
    };
}

/**
 * Tells the user in one toast what to do when .NET does not start, and when it has not started some time after this
 * call. The toast stays until the user closes it or .NET runs. A failure after the toast about a late start gets a
 * new one in its place, so that the user sees it also after closing the one before.
 */
export function ShowDotNetStart(start: IDotNetStart, toasts: IToastCommands): void {
    let shown: number | null = null;

    /** Shows the content in place of the toast that shows, or none. */
    function ShowOnly(content: IToastContent | null): void {
        if (shown !== null) {
            toasts.Close(shown);
        }

        shown = content === null ? null : toasts.Show(content);
    }

    const timer = setTimeout(() => {
        ShowOnly(_lateContent);
    }, _startSeconds * MillisecondsPerSecond);
    start.Watch(state => {
        if (state.Kind !== "Starting") {
            clearTimeout(timer);
            ShowOnly(state.Kind === "Failed" ? FailureContent(state.Reason) : null);
        }
    });
}