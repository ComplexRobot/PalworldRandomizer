import { EnterKey } from "./EnterKey.ts";

/** The selector of the controls that the browser clicks at each press of Enter. */
const _clickedByEnter = "button, summary";

/**
 * Cancels each repeat of a held Enter on a control that the browser would click again. The press can have moved the
 * focus to another control, which a repeat would click too.
 */
export function ClickOncePerEnter(document: Document): void {
    document.addEventListener("keydown", event => {
        if (event.repeat && event.key === EnterKey && event.target instanceof Element
            && event.target.matches(_clickedByEnter)) {
            event.preventDefault();
        }
    });
}