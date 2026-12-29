/** How the focus moves once a filter is gone, so that the page keeps its place. */
export const FilterFocusOptions: Readonly<FocusOptions> = { preventScroll: true };

/** The class of the button of each active filter. */
export const ActiveFilterClass = "active-filter";

/**
 * The button of the active filter that takes the place of the one with the button once this goes, or that before it
 * when it is the last one. Null when it is the only one.
 */
export function FilterBeside(button: Element): HTMLElement | null {
    return [button.nextElementSibling, button.previousElementSibling].filter(beside => beside instanceof HTMLElement)
        .find(beside => beside.matches(`.${ActiveFilterClass}`)) ?? null;
}