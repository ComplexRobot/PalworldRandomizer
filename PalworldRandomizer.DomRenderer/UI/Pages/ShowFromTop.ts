import { PageAround } from "./PageAround.ts";
import { TellNewContent } from "./PageEvents.ts";
import { FocusPage } from "./PageFocus.ts";

/**
 * Shows the main part of a page, which has a new content, from its top. When the control with the focus went with the
 * former content, the page takes the focus, so that the keyboard goes on from there.
 */
export function ShowFromTop(mainPart: HTMLElement): void {
    if (mainPart.parentElement !== null) {
        mainPart.parentElement.scrollTop = 0;
        TellNewContent(mainPart.parentElement);
    }

    const page = PageAround(mainPart);

    if (document.activeElement === document.body && page !== null) {
        FocusPage(page);
    }
}