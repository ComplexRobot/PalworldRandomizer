import { TextOf } from "../Texts/Texts.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";

/**
 * Shows a toast that stays until the user closes it. It says that the browser does not let .NET run, and what the user
 * can do.
 */
export function ShowBlockedDotNet(toasts: IToastCommands): void {
    toasts.Show({
        Title: texts => TextOf(texts, "DotNetBlockedTitle"),
        Text: texts => TextOf(texts, "DotNetBlockedText"),
        Important: true,
    });
}