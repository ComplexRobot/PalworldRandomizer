import { LastFocus } from "../Shared/LastFocus.ts";

/** Whether the element or one inside it has the focus. */
function HoldsFocus(element: HTMLElement | null): boolean {
    return element?.contains(document.activeElement) === true;
}

/** The way of the focus between a panel and the strip that stands in its place while it is hidden. */
export class PanelFocus {
    /** The element in the body of the panel that had the focus last. */
    private readonly _last = new LastFocus();

    /** Notes each element of the body of the panel that gets the focus, until the returned call. */
    public Note(body: HTMLElement): () => void {
        return this._last.Note(body);
    }

    /** Moves the focus from the panel, which is now hidden, to its strip. */
    public Leave(panel: HTMLElement | null, strip: HTMLElement | null): void {
        if (HoldsFocus(panel)) {
            strip?.focus({ preventScroll: true });
        }
    }

    /**
     * Moves the focus from the strip into the panel, which is now open: to the element of its body that had it last,
     * or to the button that hides the panel when none had it or that element does not take it.
     */
    public Enter(strip: HTMLElement | null, hideButton: HTMLElement | null): void {
        if (HoldsFocus(strip)) {
            this._last.Return(hideButton);
        }
    }
}