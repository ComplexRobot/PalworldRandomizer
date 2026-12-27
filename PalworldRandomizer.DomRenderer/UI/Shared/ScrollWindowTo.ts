/**
 * Scrolls the window as far as it must to show the element, or its top when it is higher than the window. Does nothing
 * without an element.
 */
export function ScrollWindowTo(element: Element | null): void {
    element?.scrollIntoView({ block: "nearest" });
}