import { fireEvent } from "@testing-library/react";

/**
 * Replaces the text of the box in one step, past the property that React puts on the box to notice changes by code.
 * Does so without user-event, whose focus method ends the watch of React for updates while a tab comes on the screen.
 */
export function TypeAtOnce(box: HTMLElement, text: string): void {
    Reflect.set(Reflect.getPrototypeOf(box) ?? box, "value", text, box);
    fireEvent.input(box);
}