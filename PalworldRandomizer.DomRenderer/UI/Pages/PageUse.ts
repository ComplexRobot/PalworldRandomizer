import { BackButton, ForwardButton } from "../Shared/MouseButtons.ts";
import { WatchEvents } from "../Shared/WatchEvents.ts";
import { FocusPage } from "./PageFocus.ts";

/** The values of button of a mouse event for the buttons that go through a history and click nothing. */
const _historyButtons: readonly number[] = [BackButton, ForwardButton];

/**
 * Calls use when the user clicks in the page or moves the focus into it, until the returned call. A press first gives
 * the page the focus, which the browser then gives to what the press hit. So the page also has it after a press that
 * moves no focus, such as one on a scroll bar. A press of a button that goes through a history is canceled, because
 * the browser would move the focus into the page on it. The browser goes through its own history on the release.
 */
export function WatchUse(page: HTMLElement, use: () => void): () => void {
    /** Gives the page the focus on a press of a button that clicks, and keeps it out of the page on another one. */
    function TakePress(event: MouseEvent): void {
        if (_historyButtons.includes(event.button)) {
            event.preventDefault();
        } else {
            FocusPage(page);
            use();
        }
    }

    const endPresses = WatchEvents(page, "mousedown", TakePress);
    const endFocus = WatchEvents(page, "focusin", use);
    return () => {
        endPresses();
        endFocus();
    };
}