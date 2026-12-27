import { TextOf } from "../UI/Texts/Texts.ts";
import type { IToastCommands } from "../UI/Toasts/IToastCommands.ts";
import { NamedToasts } from "../UI/Toasts/NamedToasts.ts";
import type { BrowserGameFiles } from "./BrowserGameFiles.ts";

/** The name of the toast. */
const _name = "SmallWindow";

/**
 * Tells the user from now on in a toast when the browser opens no dialog because its window is too small, and what to
 * do. The toast goes after the next dialog that opens.
 */
export function ShowRefusals(files: Pick<BrowserGameFiles, "WatchRefusals">, toasts: IToastCommands): void {
    const shown = new NamedToasts<typeof _name>(toasts);
    files.WatchRefusals(isRefused => {
        if (isRefused) {
            shown.Show(_name, {
                Title: texts => TextOf(texts, "SmallWindowTitle"),
                Text: texts => TextOf(texts, "SmallWindowText"),
                Important: true,
            });
        } else {
            shown.Close(_name);
        }
    });
}