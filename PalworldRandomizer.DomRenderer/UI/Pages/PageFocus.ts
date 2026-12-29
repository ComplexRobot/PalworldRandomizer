import { ShownMainPartSelector } from "../Docking/ShownMainPartSelector.ts";
import { WatchEvents } from "../Shared/WatchEvents.ts";
import { InHiddenCategory } from "./HiddenCategory.ts";
import { PageAround } from "./PageAround.ts";

/** The attribute that has the style sheets draw a ring around the main part while it has the focus. */
const _ringAttribute = "data-shows-focus";

/** How the app itself gives the focus to a page: at the place to which the user scrolled it, and without a ring. */
export const PageFocusOptions: Readonly<FocusOptions> = { preventScroll: true, focusVisible: false };

/**
 * The element that takes the focus for the whole page, so that the keys scroll the page: its main part when it shows a
 * category, or the page itself when it has none or a panel covers the main part.
 */
export function FocusedPart(page: HTMLElement): HTMLElement {
    return page.querySelector<HTMLElement>(ShownMainPartSelector) ?? page;
}

/** Gives the focus to the page, but to none of its controls. */
export function FocusPage(page: HTMLElement): void {
    FocusedPart(page).focus(PageFocusOptions);
}

/**
 * Gives the focus to the page around the main part when the control that had it went with the former content, so that
 * the keyboard goes on from there. A browser can leave the focus on a control in a category that it no longer shows.
 */
export function TakeLostFocus(mainPart: HTMLElement): void {
    const page = PageAround(mainPart);
    const focused = document.activeElement;

    if (page !== null && (focused === document.body || focused?.matches(InHiddenCategory) === true)) {
        FocusPage(page);
    }
}

/**
 * Has the main part of the page show a ring from each time that the focus reaches it by a key until a press in the
 * page, until the returned call. The browser tells how the focus came only when it comes: at the first key after a
 * click, Chromium counts the focus as one by a key.
 */
export function WatchRing(page: HTMLElement): () => void {
    const endFocus = WatchEvents(page, "focusin", ({ target }) => {
        if (target instanceof HTMLElement && target.matches(ShownMainPartSelector)) {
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