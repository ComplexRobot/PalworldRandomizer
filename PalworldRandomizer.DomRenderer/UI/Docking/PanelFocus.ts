import { IsTouchScreen } from "../Shared/TouchScreen.ts";

/** Gives the focus to the second element when the first one holds it. */
function HandOver(from: HTMLElement | null, to: HTMLElement | null): void {
    if (from?.contains(document.activeElement) === true) {
        to?.focus({ preventScroll: true });
    }
}

/** The way of the focus between a panel and the strip that stands in its place while it is hidden. */
export class PanelFocus {
    /** The element in the body of the panel that had the focus last, or null while none had it. */
    private _last: HTMLElement | null = null;

    /** Notes each element of the body of the panel that gets the focus, until the returned call. */
    public Note(body: HTMLElement): () => void {
        /** Notes the element that got the focus. */
        const noteFocused = (event: FocusEvent): void => {
            this._last = event.target instanceof HTMLElement ? event.target : null;
        };
        body.addEventListener("focusin", noteFocused);
        return () => {
            body.removeEventListener("focusin", noteFocused);
        };
    }

    /** Moves the focus from the panel, which is now hidden, to its strip. */
    public Leave(panel: HTMLElement | null, strip: HTMLElement | null): void {
        HandOver(panel, strip);
    }

    /**
     * Moves the focus from the strip into the panel, which is now open: to the element of its body that had it last,
     * else to the button that hides the panel. On a touch screen that button always gets it.
     */
    public Enter(strip: HTMLElement | null, hideButton: HTMLElement | null): void {
        HandOver(strip, this._last?.isConnected === true && !IsTouchScreen() ? this._last : hideButton);
    }
}