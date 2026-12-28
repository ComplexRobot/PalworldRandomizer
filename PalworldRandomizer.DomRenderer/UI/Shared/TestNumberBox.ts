import { fireEvent } from "@testing-library/react";
import type { PointerPlace } from "./PointerPlace.ts";
import { TestPointer } from "./TestPointer.ts";

/** Where the tests press the pointer, in pixels from the left side. */
const _start = 100;

/** Sends the box an event of the pointer of the type, which is at the distance across from where the tests press. */
export function SendPointer(event: "pointerDown" | "pointerMove" | "pointerUp", box: HTMLElement, pointerType: string,
    distance: number): void {
    const details: PointerEventInit = {
        ...TestPointer, pointerType, clientX: _start + distance, button: event === "pointerMove" ? -1 : 0,
        buttons: event === "pointerUp" ? 0 : 1,
    };
    fireEvent[event](box, details);
}

/** The mouse on the box at the distance across from where the tests press. */
export function MouseOn(box: HTMLElement, distance: number): PointerPlace {
    return { target: box, coords: { clientX: _start + distance, clientY: 10 } };
}

/** The selected text in the box. */
export function SelectedText(box: HTMLInputElement): string {
    return box.value.slice(box.selectionStart ?? 0, box.selectionEnd ?? 0);
}