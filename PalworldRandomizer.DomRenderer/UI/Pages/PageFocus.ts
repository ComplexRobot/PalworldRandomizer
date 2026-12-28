import { WatchEvents } from "../Shared/WatchEvents.ts";

/** The selector of a main part that takes the focus while it shows. While a panel covers it, it has no data-part. */
const _shownMainPart = ".docked-part[data-part][tabindex]";

/** The attribute that has the style sheets draw a ring around the main part while it has the focus. */
const _ringAttribute = "data-shows-focus";

/** How the app itself gives the focus to a page: at the place to which the user scrolled it, and without a ring. */
export const PageFocusOptions: Readonly<FocusOptions> = { preventScroll: true, focusVisible: false };

/**
 * The element that takes the focus for the whole page, so that the keys scroll the page: its main part when it shows a
 * category, or the page itself when it has none or a panel covers the main part.
 */
export function FocusedPart(page: HTMLElement): HTMLElement {
    return page.querySelector<HTMLElement>(_shownMainPart) ?? page;
}

/** Gives the focus to the page, but to none of its controls. */
export function FocusPage(page: HTMLElement): void {
    FocusedPart(page).focus(PageFocusOptions);
}

/**
 * Has the main part of the page show a ring from each time that the focus reaches it by a key until a press in the
 * page, until the returned call. The browser tells how the focus came only when it comes: at the first key after a
 * click, Chromium counts the focus as one by a key.
 */
export function WatchRing(page: HTMLElement): () => void {
    const endFocus = WatchEvents(page, "focusin", ({ target }) => {
        if (target instanceof HTMLElement && target.matches(_shownMainPart)) {
            target.toggleAttribute(_ringAttribute, target.matches(":focus-visible"));
        }
    });
    const endPresses = WatchEvents(page, "mousedown", () => {
        FocusedPart(page).removeAttribute(_ringAttribute);
    });
    return () => {
        endFocus();
        endPresses();
    };
}