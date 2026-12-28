import { createEvent, fireEvent } from "@testing-library/react";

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

/** Sends the element the event with the time, which no browser lets a page set. */
function SendAt(element: Element, event: Event, time: number): void {
    Object.defineProperty(event, "timeStamp", { value: _start + time });
    fireEvent(element, event);
}

/** Clicks the element, for the first time with the mouse unless told otherwise. A finger or a pen taps it. */
export function ClickAt(element: Element, way: Partial<IClickWay> = {}): void {
    const { Pointer: pointerType = "mouse", Time: time = 0, Distance: distance = 0, Count: detail = 1 } = way;
    const press: PointerEventInit = { pointerType, clientX: _place + distance, clientY: _place };
    const click: PointerEventInit = { ...press, detail };
    SendAt(element, createEvent.pointerDown(element, press), time);
    SendAt(element, createEvent.mouseDown(element, click), time);
    SendAt(element, createEvent.click(element, click), time);
}

/** Clicks beside every control, which ends the wait of the page for a second click after an earlier test. */
export function EndClicks(): void {
    ClickAt(document.body);
}

/**
 * Clicks the first element and then, with the second click of the same double-click, what lies under the pointer by
 * then. The browser counts the second tap of a finger as a first click, as Safari does on an iPhone.
 */
export function DoubleClick(pointer: "mouse" | "touch", first: Element, below: () => Element): void {
    EndClicks();
    ClickAt(first, { Pointer: pointer });
    ClickAt(below(), { Pointer: pointer, Time: 250, Count: pointer === "mouse" ? 2 : 1 });
}