import { TellNewContent } from "./PageEvents.ts";

/** The selector of the page around a main part, which can take the focus itself. */
const _page = "[role=tabpanel]";

/**
 * Shows the main part of a page, which has a new content, from its top. When the control with the focus went with the
 * former content, the page takes the focus, so that the keyboard goes on from there.
 */
export function ShowFromTop(mainPart: HTMLElement): void {
    if (mainPart.parentElement !== null) {
        mainPart.parentElement.scrollTop = 0;
        TellNewContent(mainPart.parentElement);
    }

    if (document.activeElement === document.body) {
        mainPart.closest<HTMLElement>(_page)?.focus({ preventScroll: true });
    }
}