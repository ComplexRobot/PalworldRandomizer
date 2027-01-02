import { screen } from "@testing-library/react";

/** The attribute of an open popover of the tests. */
const _openAttribute = "data-test-open";

/** The one pop-up list of the page, which jsdom hides from assistive technology. */
export function List(): HTMLElement {
    return screen.getByRole("menu", { hidden: true });
}

/** The rows of the one pop-up list of the page. */
export function Rows(): readonly HTMLElement[] {
    return Array.from(List().querySelectorAll("button"));
}

/** Whether the popover is open. */
export function IsOpen(popover: Element): boolean {
    return popover.hasAttribute(_openAttribute);
}

/**
 * Opens or closes the popover between its two events, or does nothing when it is in that state. The style shows the
 * open popover, since the style sheet of jsdom hides each one and jsdom gives the focus to no hidden element.
 */
function SetOpen(popover: HTMLElement, open: boolean): void {
    if (IsOpen(popover) !== open) {
        const oldState = open ? "closed" : "open";
        const newState = open ? "open" : "closed";
        popover.dispatchEvent(new ToggleEvent("beforetoggle", { oldState, newState }));
        popover.toggleAttribute(_openAttribute, open);
        popover.style.display = open ? "block" : "";
        popover.dispatchEvent(new ToggleEvent("toggle", { oldState, newState }));
    }
}

/**
 * Gives the elements of the page the methods of popovers that jsdom lacks and that the pop-up list calls. What the
 * browser does by itself, such as to close on Escape and to give the focus back, stays missing.
 */
export function AddPopovers(): void {
    Object.defineProperties(HTMLElement.prototype, {
        hidePopover: {
            configurable: true,

            /** Closes the popover. */
            value(this: HTMLElement): void {
                SetOpen(this, false);
            },
        },
        togglePopover: {
            configurable: true,

            /** Opens the closed popover or closes the open one, and tells whether it is open then. */
            value(this: HTMLElement): boolean {
                SetOpen(this, !IsOpen(this));
                return IsOpen(this);
            },
        },
    });
}