import type { IContentsState } from "./IContentsState.ts";

/** The height of a box that keeps it, in CSS pixels, and how many times as wide as high a box that grows is. */
const _boxHeight = 120;
const _growingBoxRatio = 4;

/** The height of the text box in CSS pixels, which leaves what lies below it at its place at every text size. */
const _textBoxHeight = 24;

/** The width and the height of what lies in the box below its text box, in CSS pixels, so that the box can scroll. */
const _fillerSize = 3000;

/** The length of the count of CSS pixels, as a style takes it. */
function Pixels(count: number): string {
    return `${String(count)}px`;
}

/** Whether the element shows, which it does not in the page of another tab or in a hidden panel. */
export function IsShown(element: Element): boolean {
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

    /**
     * Puts new contents of the name at the start of the one element that shows and matches the selector. Their box
     * keeps its height, or grows with its width.
     */
    public Put(selector: string, name: string, grows: boolean): void {
        const places = Array.from(this._document.querySelectorAll(selector)).filter(IsShown);
        const [place] = places;

        if (place === undefined || places.length > 1) {
            throw new Error(`The page shows ${String(places.length)} elements for ${selector}, not one.`);
        }

        const contents = this.NewContents(name, grows);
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
     * box to which it gives the focus in a page where nothing had the focus yet. The wheel over a box that grows never
     * scrolls what lies around it. Such a box also turns off the help by which Chrome brings it back to its place
     * after it grew, because Chrome does not do so for all content.
     */
    private NewContents(name: string, grows: boolean): IContents {
        const textBox = this._document.createElement("input");
        textBox.setAttribute("aria-label", name);
        textBox.setAttribute("autocorrect", "off");
        textBox.autocomplete = "off";
        textBox.spellcheck = false;
        textBox.style.display = "block";
        textBox.style.height = Pixels(_textBoxHeight);
        const filler = this._document.createElement("div");
        filler.style.width = Pixels(_fillerSize);
        filler.style.height = Pixels(_fillerSize);
        const box = this._document.createElement("div");
        box.style.overflow = "auto";

        if (grows) {
            box.style.aspectRatio = String(_growingBoxRatio);
            box.style.overscrollBehavior = "contain";
            box.style.setProperty("overflow-anchor", "none");
        } else {
            box.style.height = Pixels(_boxHeight);
        }

        box.append(textBox, filler);
        return { Box: box, TextBox: textBox };
    }
}