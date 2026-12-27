import { IsTouchScreen } from "./TouchScreen.ts";

/**
 * Gives the focus to the control. Gives it to the other element instead when no control is given, when the control does
 * not take the focus, as one in a hidden panel, and on a touch screen.
 */
export function FocusControl(control: HTMLElement | null, other: HTMLElement | null): void {
    if (!IsTouchScreen()) {
        control?.focus({ preventScroll: true });
    }

    if (control === null || document.activeElement !== control) {
        other?.focus({ preventScroll: true });
    }
}

/** The element inside another one that had the focus last. */
export class LastFocus {
    /** The element that had the focus last, or null while none had it. */
    private _element: HTMLElement | null = null;

    /** Whether the element left the document with the focus, so that no element has it now. */
    public get IsLost(): boolean {
        return this._element?.isConnected === false && document.activeElement === document.body;
    }

    /** Notes the container and each element in it that gets the focus, until the returned call. */
    public Note(container: HTMLElement): () => void {
        /** Notes the element that got the focus. */
        const noteFocused = (event: FocusEvent): void => {
            this._element = event.target instanceof HTMLElement ? event.target : null;
        };
        container.addEventListener("focusin", noteFocused);
        return () => {
            container.removeEventListener("focusin", noteFocused);
        };
    }

    /**
     * Gives the focus back to the element that had it last, or to the first control when none had it or the element is
     * gone. The other element gets it as FocusControl says.
     */
    public Return(other: HTMLElement | null, first: HTMLElement | null = null): void {
        FocusControl(this._element?.isConnected === true ? this._element : first, other);
    }
}