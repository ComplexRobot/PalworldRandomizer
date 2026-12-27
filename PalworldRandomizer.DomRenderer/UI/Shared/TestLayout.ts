import { AddObserver } from "./TestObserver.ts";

/** Gives the page what jsdom lacks, since it lays nothing out, and what the window and the page area call. */
export function AddLayout(): void {
    AddObserver();
    Object.defineProperty(Element.prototype, "scrollIntoView",
        { value: () => undefined, configurable: true, writable: true });
}