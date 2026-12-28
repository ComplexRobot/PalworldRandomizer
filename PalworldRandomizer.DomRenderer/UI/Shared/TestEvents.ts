import { fireEvent } from "@testing-library/react";

/** Sends the element the event as one that happened at the time in milliseconds, which no browser lets a page set. */
export function SendAt(element: Element, event: Event, time: number): void {
    Object.defineProperty(event, "timeStamp", { value: time });
    fireEvent(element, event);
}