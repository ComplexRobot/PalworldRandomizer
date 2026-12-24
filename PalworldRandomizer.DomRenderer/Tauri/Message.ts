import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import type { LocalizedText } from "../UI/Texts/LocalizedText.ts";
import { TextOf, type Texts } from "../UI/Texts/Texts.ts";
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

    /** Gives the texts in the present language. */
    private readonly _texts: () => Texts;

    /** Takes each error of the view. */
    private readonly _logError: (error: unknown) => void;

    /** Takes the view of the page, its window, what gives the texts and what logs an error. */
    public constructor(view: IPageView, frame: IHostWindow, texts: () => Texts, logError: (error: unknown) => void) {
        this._view = view;
        this._frame = frame;
        this._texts = texts;
        this._logError = logError;
    }

    /** Shows the heading and the text until the user closes them, which closes the window. */
    public Show(heading: LocalizedText, text: LocalizedText): void {
        const texts = this._texts();
        const title = heading(texts);
        const dialog = document.createElement("dialog");
        const button = TextElement("button", TextOf(texts, "CloseWindowButtonName"));
        button.addEventListener("click", () => {
            dialog.close();
        });
        dialog.addEventListener("close", () => {
            this._frame.Close();
        });
        dialog.ariaLabel = title;
        dialog.append(TextElement("h2", title), TextElement("p", text(texts)), button);
        document.body.append(dialog);
        this.Open(dialog).catch(this._logError);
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