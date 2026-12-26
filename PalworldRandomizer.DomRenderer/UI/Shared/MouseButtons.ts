import { IsMac } from "./System.ts";

/** The value of button of a mouse event for the left button. */
export const LeftButton = 0;

/** The bit in buttons of a mouse event that is set while the left button is down. */
export const LeftButtonBit = 1;

/** The value of button of a mouse event for the middle button. */
export const MiddleButton = 1;

/** The value of button of a mouse event for the back button on the side of a mouse. */
export const BackButton = 3;

/** The value of button of a mouse event for the forward button on the side of a mouse. */
export const ForwardButton = 4;

/**
 * Whether the mouse event is one of the left button. On a Mac, the left button with Control held is a right click, also
 * in a browser that reports the left button for it.
 */
export function IsLeftPress(event: Pick<MouseEvent, "button" | "ctrlKey">): boolean {
    return event.button === LeftButton && !(event.ctrlKey && IsMac());
}