import { ChordOf } from "./KeyPress.ts";

/** The chord by which macOS opens the context menu of the control with the focus since version 15. */
const _menuChord = "Control+Enter";

/** The selector of the controls whose context menus the chord opens. */
const _menuOwner = "button";

/** The pixels from the lower edge of the button up to the point of the menu, so that the point lies in the button. */
const _pointHeight = 1;

/**
 * Opens the context menu of the button with the focus when the user presses the chord of macOS for it. A keyboard of a
 * Mac has no menu key, and before version 15 macOS hands the page the chord instead of opening a menu. The menu opens
 * at the lower left corner of the button, as WebKit places it.
 */
export function OpenMenusByKey(document: Document): void {
    document.addEventListener("keydown", event => {
        const owner = event.target;

        if (ChordOf(event) !== _menuChord || !(owner instanceof Element && owner.matches(_menuOwner))) {
            return;
        }

        event.preventDefault();

        if (!event.repeat) {
            const { left, bottom } = owner.getBoundingClientRect();
            owner.dispatchEvent(new MouseEvent("contextmenu",
                { bubbles: true, cancelable: true, clientX: left, clientY: bottom - _pointHeight }));
        }
    });
}