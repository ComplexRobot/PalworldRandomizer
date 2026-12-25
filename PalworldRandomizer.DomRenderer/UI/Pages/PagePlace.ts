import { PlusElementId } from "../Tabs/TabElementId.ts";

/** The selector of a control of the tab strip that shows the keyboard focus, but not the plus, which opens a page. */
const _focusedInStrip = `[role=tablist] :focus-visible:not(#${PlusElementId})`;

/** The selector of the control that gets the focus in a page on which nothing had it yet. */
const _firstControl = "input[type=text]";

/** The media query of a touch screen, on which the focus in a text box can bring up the on-screen keyboard. */
const _touchScreen = "(pointer: coarse)";

/**
 * Gives the focus to the element of the page that had it last, if any, else to the text box of the page, else to the
 * page itself. On a touch screen the page itself always gets it.
 */
export function FocusPage(page: HTMLElement, last: HTMLElement | null = null): void {
    const control = window.matchMedia(_touchScreen).matches
        ? null : last ?? page.querySelector<HTMLElement>(_firstControl);
    (control ?? page).focus({ preventScroll: true });
}

/** The place at which the user left a page: how far it is scrolled and which of its elements had the focus. */
export class PagePlace {
    /** The pixels by which the page is scrolled down. */
    private _scrollTop = 0;

    /** The element of the page that had the focus last, or null while none had it. */
    private _focused: HTMLElement | null = null;

    /**
     * Brings the page, which came on the screen, back to its place with the focus in it, and notes its place until the
     * returned call.
     */
    public Keep(page: HTMLElement): () => void {
        /** Notes the element that got the focus. */
        const noteFocused = (event: FocusEvent): void => {
            this._focused = event.target instanceof HTMLElement ? event.target : null;
        };
        page.scrollTop = this._scrollTop;
        page.addEventListener("focusin", noteFocused);
        this.TakeFocus(page);
        return () => {
            this._scrollTop = page.scrollTop;
            page.removeEventListener("focusin", noteFocused);
        };
    }

    /**
     * Gives the page the focus, at the element that had it last. Leaves it where it is when the page has it already or
     * the user moves through the tab strip by keyboard.
     */
    private TakeFocus(page: HTMLElement): void {
        const focused = document.activeElement;

        if (!page.contains(focused) && focused?.matches(_focusedInStrip) !== true) {
            FocusPage(page, this._focused?.isConnected === true ? this._focused : null);
        }
    }
}