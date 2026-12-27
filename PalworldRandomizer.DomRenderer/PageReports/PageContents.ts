import type { IContentsState } from "./IContentsState.ts";

/** The height of the box in the page, in CSS pixels. */
const _boxHeight = 120;

/** The width and the height of what lies in the box below its text box, in CSS pixels, so that the box can scroll. */
const _fillerSize = 3000;

/** Whether the element shows, which it does not in the page of another tab or in a hidden panel. */
function IsShown(element: Element): boolean {
    return element.checkVisibility({ visibilityProperty: true });
}

/** The contents of one name. */
interface IContents {
    /** The box that scrolls. */
    readonly Box: HTMLElement;

    /** The text box at the top of the box. */
    readonly TextBox: HTMLInputElement;
}

/**
 * The contents that the tests bring into the page, because many parts of the app's pages are still empty. Contents are
 * a box that scrolls and holds a text box, and go by the label of that text box. They stay in the element that they
 * were put into, wherever the app moves it, until the app drops the element.
 */
export class PageContents {
    /** The document of the page. */
    private readonly _document: Document;

    /** The contents by their names. */
    private readonly _contents = new Map<string, IContents>();

    /** Brings contents into the page of the document. */
    public constructor(document: Document) {
        this._document = document;
    }

    /** Puts new contents of the name at the start of the one element that shows and matches the selector. */
    public Put(selector: string, name: string): void {
        const places = Array.from(this._document.querySelectorAll(selector)).filter(IsShown);
        const [place] = places;

        if (place === undefined || places.length > 1) {
            throw new Error(`The page shows ${String(places.length)} elements for ${selector}, not one.`);
        }

        const contents = this.NewContents(name);
        place.prepend(contents.Box);
        this._contents.set(name, contents);
    }

    /** The present state of the contents of the name. */
    public StateOf(name: string): IContentsState {
        const contents = this._contents.get(name);

        if (contents === undefined) {
            throw new Error(`The tests put no contents ${name} into the page.`);
        }

        const { Box: box, TextBox: textBox } = contents;
        const focused = this._document.activeElement;
        return {
            Shown: IsShown(textBox),
            Text: textBox.value,
            Selected: textBox.value.slice(textBox.selectionStart ?? 0, textBox.selectionEnd ?? 0),
            Right: box.scrollLeft,
            Down: box.scrollTop,
            Focused: focused?.getAttribute("aria-label") ?? focused?.localName ?? "",
        };
    }

    /**
     * Makes contents of the name. Their text box has no type attribute, so that the app does not take it for the text
     * box to which it gives the focus in a page where nothing had the focus yet.
     */
    private NewContents(name: string): IContents {
        const textBox = this._document.createElement("input");
        textBox.setAttribute("aria-label", name);
        textBox.setAttribute("autocorrect", "off");
        textBox.autocomplete = "off";
        textBox.spellcheck = false;
        const filler = this._document.createElement("div");
        filler.style.width = `${String(_fillerSize)}px`;
        filler.style.height = `${String(_fillerSize)}px`;
        const box = this._document.createElement("div");
        box.style.height = `${String(_boxHeight)}px`;
        box.style.overflow = "auto";
        box.append(textBox, filler);
        return { Box: box, TextBox: textBox };
    }
}