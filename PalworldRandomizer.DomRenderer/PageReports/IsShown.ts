/** Whether the element shows, which it does not in the page of another tab or in a hidden panel. */
export function IsShown(element: Element): boolean {
    return element.checkVisibility({ visibilityProperty: true });
}