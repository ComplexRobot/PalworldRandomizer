/** The selector of a whole page, which can take the focus itself. */
export const PageSelector = "[role=tabpanel]";

/** The page around the element, or null without one. */
export function PageAround(element: Element): HTMLElement | null {
    return element.closest<HTMLElement>(PageSelector);
}