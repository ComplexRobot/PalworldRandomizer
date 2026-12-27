import { createEvent, fireEvent } from "@testing-library/react";

/** A point of the window, as an event of the mouse takes it. */
type MousePoint = Readonly<Pick<MouseEventInit, "clientX" | "clientY">>;

/** What tells the events of the mouse with no button down. */
const _released: Readonly<Pick<PointerEventInit, "pointerId" | "isPrimary" | "buttons">> =
    { pointerId: 1, isPrimary: true, buttons: 0 };

/** Sends the element a move of the mouse to the point without a button, which happened at the time in milliseconds. */
export function MoveWithoutButton(target: Element, point: MousePoint, time: number): void {
    const details: PointerEventInit = { ..._released, ...point, button: -1 };
    const move = createEvent.pointerMove(target, details);
    Object.defineProperty(move, "timeStamp", { value: time });
    fireEvent(target, move);
}

/**
 * Sends the element what Safari tells when the user moves the mouse to the point with the left button down and lets go
 * at once: a move that already says that no button is down, and then the release.
 */
export function ReleaseAtOnce(target: Element, point: MousePoint): void {
    const details: PointerEventInit = { ..._released, ...point, button: 0 };
    MoveWithoutButton(target, point, 0);
    fireEvent.pointerUp(target, details);
}