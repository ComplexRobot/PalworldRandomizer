import { createEvent, fireEvent } from "@testing-library/react";
import type { MousePoint } from "./MousePoint.ts";
import { TestPointer } from "./TestPointer.ts";

/** An event that ends a drag without a release. */
type LostDrag = "pointerCancel" | "lostPointerCapture" | "blur";

/** What tells the events of the mouse with no button down. */
const _released: Readonly<Pick<PointerEventInit, "pointerId" | "isPrimary" | "buttons">> =
    { ...TestPointer, buttons: 0 };

/** Each event that ends a drag without a release. */
export const LostDrags: readonly LostDrag[] = ["pointerCancel", "lostPointerCapture", "blur"];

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

/** Sends the event that ends a drag to the element that captured the pointer, or a lost focus to the window. */
export function LoseDrag(end: LostDrag, captor: Element): void {
    fireEvent[end](end === "blur" ? window : captor, TestPointer);
}