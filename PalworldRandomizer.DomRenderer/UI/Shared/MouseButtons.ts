import { IsMac } from "./System.ts";

/** The value of button of a mouse event for the left button. */
export const LeftButton = 0;

/** The bit in buttons of a mouse event that is set while the left button is down. */
const _leftButtonBit = 1;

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

/** Whether the left button is down at the event. A finger and the tip of a pen count as one. */
export function IsLeftDown(event: Pick<MouseEvent, "buttons">): boolean {
    return (event.buttons & _leftButtonBit) !== 0;
}

/**
 * Whether the left button went down with the event of a pointer. That can be a move, because WebKitGTK sends a press as
 * one when it missed the release before, as after a drag of the window under xfwm4. Safari can tell of a pointerdown
 * that no button is down, when the button came up before it handled the press.
 */
export function IsPointerPress(event: Pick<PointerEvent, "type" | "button" | "buttons" | "ctrlKey">): boolean {
    return IsLeftPress(event) && (event.type === "pointerdown" || IsLeftDown(event));
}