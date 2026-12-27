import type { MouseEvent } from "react";
import { IsByPointer } from "../../Renderer/PointerClicks.ts";
import { TellFreeFocus } from "../Pages/PageEvents.ts";

/**
 * Leaves the keyboard focus in the page on a press of a mouse button in the strip. When a control of the strip has the
 * focus, the press takes it away, so that the page in use takes it, and a page that the press shows then takes it from
 * there. A press by assistive technology leaves it where it is.
 */
export function LeaveFocusInPage(event: MouseEvent<HTMLElement>): void {
    const focused = document.activeElement;
    event.preventDefault();

    if (IsByPointer(event.nativeEvent) && focused instanceof HTMLElement && event.currentTarget.contains(focused)) {
        focused.blur();
        TellFreeFocus();
    }
}