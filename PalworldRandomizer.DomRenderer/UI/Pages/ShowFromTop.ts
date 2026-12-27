import { PageAround } from "./PageAround.ts";
import { TellNewContent } from "./PageEvents.ts";

/**
 * Shows the main part of a page, which has a new content, from its top. The scroller is the element that scrolls it.
 * When the control with the focus went with the former content, the page takes the focus, so that the keyboard goes on
 * from there.
 */
export function ShowFromTop(scroller: HTMLElement): void {
    scroller.scrollTop = 0;
    TellNewContent(scroller);

    if (document.activeElement === document.body) {
        PageAround(scroller)?.focus({ preventScroll: true });
    }
}