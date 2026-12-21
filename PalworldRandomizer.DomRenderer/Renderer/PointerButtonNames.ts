import type { PointerButtons } from "../Wire/WireNames.ts";

/** A button of a mouse or another pointer, as the messages name it. */
export type PointerButton = (typeof PointerButtons)[number];

/** The pointer button of each value of the property button of a mouse event. */
const _pointerButtons: ReadonlyMap<number, PointerButton> = new Map<number, PointerButton>([
    [0, "Left"], [1, "Middle"], [2, "Right"], [3, "Back"], [4, "Forward"],
]);

/** The pointer button that the mouse event tells of, or undefined for a button that the messages do not name. */
export function PointerButtonOf(event: MouseEvent): PointerButton | undefined {
    return _pointerButtons.get(event.button);
}