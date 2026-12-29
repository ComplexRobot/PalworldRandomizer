import { LastFocus } from "../Shared/LastFocus.ts";
import { PlusElementId, StripSelector } from "../Tabs/TabElementId.ts";
import { InHiddenCategory } from "./HiddenCategory.ts";
import { FocusedPart, PageFocusOptions } from "./PageFocus.ts";
import type { ScrollPlaces } from "./ScrollPlaces.ts";

/** The selector of a control of the tab strip that shows the keyboard focus, but not the plus, which opens a page. */
const _focusedInStrip = `${StripSelector} :focus-visible:not(#${PlusElementId})`;

/**
 * The text box of the page that gets the focus when no control had it yet or the one that had it is gone, or null. A
 * number box does not get it, because the arrow keys would then change its number and not scroll the page.
 */
function FirstTextBox(page: HTMLElement): HTMLElement | null {
    return page.querySelector<HTMLElement>(`input[type=text]:not([role=spinbutton], ${InHiddenCategory})`);
}

/** The place at which the user left a page: how far it and its parts are scrolled, and which element had the focus. */
export class PagePlace {
    /** How far the page and the elements in it are scrolled. */
    private readonly _scroll: ScrollPlaces;

    /** The element of the page that had the focus last. */
    private readonly _focus = new LastFocus();

    /** Takes the scroll places of the tab, which outlast the page. */
    public constructor(scroll: ScrollPlaces) {
        this._scroll = scroll;
    }

    /** Brings the page, which came on the screen, back to its place, and notes its place until the returned call. */
    public Keep(page: HTMLElement): () => void {
        const endScroll = this._scroll.Keep(page);
        const endFocus = this._focus.Note(page);
        return () => {
            endScroll();
            endFocus();
        };
    }

    /**
     * Gives the page in use the focus: at the element that had it last, or at the text box of the page when none had it
     * yet or that element is gone. The element that FocusedPart tells gets it when the page has no such control, when
     * the control does not take it, and always on a touch screen. Leaves the focus where it is when the page has it
     * already or the user moves through the tab strip by keyboard.
     */
    public TakeFocus(page: HTMLElement): void {
        const focused = document.activeElement;

        if (!page.contains(focused) && focused?.matches(_focusedInStrip) !== true) {
            this._focus.Return(FocusedPart(page), FirstTextBox(page), PageFocusOptions);
        }
    }
}