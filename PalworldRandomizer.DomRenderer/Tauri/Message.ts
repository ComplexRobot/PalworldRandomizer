import { ErrorText } from "../Renderer/ErrorText.ts";
import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { LogError } from "./HostLog.ts";
import type { IMessage } from "./IMessage.js";
import type { IPageView } from "./IPageView.js";

/** The element of the kind with the text. */
function TextElement(kind: "button" | "h2" | "p", text: string): HTMLElement {
    const element = document.createElement(kind);
    element.textContent = text;
    return element;
}

/** The message in a dialog of the page, over everything else in it. */
export class Message implements IMessage {
    /** The view of the page. */
    private readonly _view: IPageView;

    /** The window, which closes with the message. */
    private readonly _frame: IHostWindow;

    /** Shows its messages in the view of the window. */
    public constructor(view: IPageView, frame: IHostWindow) {
        this._view = view;
        this._frame = frame;
    }

    /** Shows the heading and the text until the user closes them, which closes the window. Logs them too. */
    public Show(heading: string, text: string): void {
        LogError(`${heading}: ${text}`);
        const dialog = document.createElement("dialog");
        const button = TextElement("button", "Close");
        button.addEventListener("click", () => {
            dialog.close();
        });
        dialog.addEventListener("close", () => {
            this._frame.Close();
        });
        dialog.ariaLabel = heading;
        dialog.append(TextElement("h2", heading), TextElement("p", text), button);
        document.body.append(dialog);
        this.Open(dialog).catch((failure: unknown) => {
            LogError(ErrorText(failure));
        });
    }

    /** Puts the page over the splash and then opens the dialog in it, also when the page stays where it is. */
    private async Open(dialog: HTMLDialogElement): Promise<void> {
        try {
            await this._view.Cover();
            await this._view.Attach();
        } finally {
            dialog.showModal();
        }
    }
}