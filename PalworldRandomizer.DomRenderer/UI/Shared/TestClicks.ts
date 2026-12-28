import { createEvent, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { SendAt } from "./TestEvents.ts";

/** How a pointer clicks. */
interface IClickWay {
    /** The type of the pointer. */
    readonly Pointer: "mouse" | "pen" | "touch";

    /** When it clicks, in milliseconds after the first click of the test. */
    readonly Time: number;

    /** How far to the right of the first click it clicks, in pixels. */
    readonly Distance: number;

    /** The number of this click among those of a double-click, as the browser counts it. */
    readonly Count: number;
}

/** The time of the first click in milliseconds, and its place from the left side and from the top in pixels. */
const _start = 1000;
const _place = 100;

/** The pointers with which a user double-clicks or double-taps. */
export const DoubleClickPointers = ["mouse", "touch"] as const;

/** Clicks the button of the name. */
export async function Click(name: string): Promise<void> {
    await userEvent.click(screen.getByRole("button", { name }));
}

/** Clicks the element, for the first time with the mouse unless told otherwise. A finger or a pen taps it. */
export function ClickAt(element: Element, way: Partial<IClickWay> = {}): void {
    const { Pointer: pointerType = "mouse", Time: time = 0, Distance: distance = 0, Count: detail = 1 } = way;
    const press: PointerEventInit = { pointerType, clientX: _place + distance, clientY: _place };
    const click: PointerEventInit = { ...press, detail };
    const moment = _start + time;
    SendAt(element, createEvent.pointerDown(element, press), moment);
    SendAt(element, createEvent.mouseDown(element, click), moment);
    SendAt(element, createEvent.click(element, click), moment);
}

/** Clicks beside every control, which ends the wait of the page for a second click after an earlier test. */
export function EndClicks(): void {
    ClickAt(document.body);
}

/**
 * Clicks the first element and then, with the second click of the same double-click, what lies under the pointer by
 * then. The browser counts the second tap of a finger as a first click, as Safari does on an iPhone in a page that does
 * not listen for double-clicks.
 */
export function DoubleClick(pointer: (typeof DoubleClickPointers)[number], first: Element,
    below: () => Element): void {
    EndClicks();
    ClickAt(first, { Pointer: pointer });
    ClickAt(below(), { Pointer: pointer, Time: 250, Count: pointer === "mouse" ? 2 : 1 });
}