import { mock } from "node:test";
import { SetRem } from "../Docking/TestRem.ts";
import { StripSelector } from "./TabElementId.ts";

/** The width and the height of each entry of the strip in the tests, since jsdom does not lay out the page. */
export const EntrySize = 100;

/**
 * Puts the entries of the strip side by side in one row, each at its place among the others with its buttons. The page
 * area and the layer over it take the room of the window below that row, which is large enough for docked pages.
 */
export function LayOutEntries(): void {
    SetRem();
    mock.method(Element.prototype, "getBoundingClientRect", function (this: Element) {
        if (this.matches(".page-area, .tab-drop-layer")) {
            return new DOMRect(0, EntrySize, window.innerWidth, window.innerHeight - EntrySize);
        }

        const entry = this.closest(`${StripSelector} > *`) ?? this;
        const place = Array.from(entry.parentElement?.children ?? []).indexOf(entry);
        return this.role === "tablist" ? new DOMRect(0, 0, this.children.length * EntrySize, EntrySize)
            : new DOMRect(place * EntrySize, 0, EntrySize, EntrySize);
    });
}