import type { DOMAttributes } from "react";
import { IsByPointer } from "../../Renderer/PointerClicks.ts";

/** The value of button of a mouse event for the left button. */
export const LeftButton = 0;

/**
 * The handlers of a button that acts once on the press of the left mouse button, and not on its release. The keyboard
 * and assistive technology click the button without such a press.
 */
export function PressHandlers(act: () => void): Pick<DOMAttributes<HTMLElement>, "onMouseDown" | "onClick"> {
    return {
        onMouseDown: event => {
            if (event.button === LeftButton && IsByPointer(event.nativeEvent)) {
                act();
            }
        },
        onClick: event => {
            if (!IsByPointer(event.nativeEvent)) {
                act();
            }
        },
    };
}