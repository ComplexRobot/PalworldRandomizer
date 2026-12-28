import { IsTouchScreen } from "./TouchScreen.ts";
import { WatchEvents } from "./WatchEvents.ts";

/** How the focus comes back unless the caller asks for another way: without a change of what shows. */
const _inPlace: Readonly<FocusOptions> = { preventScroll: true };

/**
 * Gives the focus to the control. Gives it to the other element as the options say instead when no control is given,
 * when the control does not take the focus, as one in a hidden panel, and on a touch screen.
 */
function FocusControl(control: HTMLElement | null, other: HTMLElement | null, options: Readonly<FocusOptions>): void {
    if (!IsTouchScreen()) {
        control?.focus(_inPlace);
    }

    if (control === null || document.activeElement !== control) {
        other?.focus(options);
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
        return WatchEvents(container, "focusin", event => {
            this._element = event.target instanceof HTMLElement ? event.target : null;
        });
    }

    /**
     * Gives the focus back to the element that had it last, or to the first control when none had it or the element is
     * gone. The other element gets it as FocusControl says, and also when it or an element around it had it last.
     */
    public Return(other: HTMLElement | null, first: HTMLElement | null = null, options = _inPlace): void {
        const last = this._element?.isConnected === true ? this._element : first;
        FocusControl(last?.contains(other) === true ? null : last, other, options);
    }
}