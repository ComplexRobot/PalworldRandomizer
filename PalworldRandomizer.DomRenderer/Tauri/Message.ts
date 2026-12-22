import { error } from "@tauri-apps/plugin-log";
import type { HostWindow } from "./HostWindow.ts";

/** The element of the kind with the text. */
function TextElement(kind: "button" | "h2" | "p", text: string): HTMLElement {
    const element = document.createElement(kind);
    element.textContent = text;
    return element;
}

/**
 * Shows the heading and the text over the page until the user closes them, which closes the window. Writes them to the
 * standard output of the host too.
 */
export function ShowMessage(window: HostWindow, heading: string, text: string): void {
    void error(`${heading}: ${text}`);
    const dialog = document.createElement("dialog");
    const button = TextElement("button", "Close");
    button.addEventListener("click", () => {
        dialog.close();
    });
    dialog.addEventListener("close", () => {
        window.Close();
    });
    dialog.ariaLabel = heading;
    dialog.append(TextElement("h2", heading), TextElement("p", text), button);
    document.body.append(dialog);
    dialog.showModal();
}