/** The count of clicks of a mouse event that no press of a pointer started, such as a click by the keyboard. */
const _noClicks = 0;

/** The count of clicks of a mouse event at the first click of a series. */
const _firstClick = 1;

/**
 * Whether a press of a pointer started the mouse event, which then counts its clicks from 1 up. A click by the keyboard
 * counts none, and neither does the press that Chromium dispatches before a click by assistive technology.
 */
export function IsByPointer(event: MouseEvent): boolean {
    return event.detail !== _noClicks;
}

/** Whether the browser counts the mouse event as part of the second click of a double-click, or of a later one. */
export function IsLaterClick(event: MouseEvent): boolean {
    return event.detail > _firstClick;
}