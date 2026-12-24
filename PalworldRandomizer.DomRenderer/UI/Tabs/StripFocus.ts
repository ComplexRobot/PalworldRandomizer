import type { MouseEvent } from "react";
import { IsByPointer } from "../../Renderer/PointerClicks.ts";

/**
 * Leaves the keyboard focus in the page on a press of a mouse button in the strip. The press also takes the focus from
 * a control of the strip, so that the page that the press shows gets it. A press by assistive technology leaves it
 * there.
 */
export function LeaveFocusInPage(event: MouseEvent<HTMLElement>): void {
    const focused = document.activeElement;
    event.preventDefault();

    if (IsByPointer(event.nativeEvent) && focused instanceof HTMLElement && event.currentTarget.contains(focused)) {
        focused.blur();
    }
}