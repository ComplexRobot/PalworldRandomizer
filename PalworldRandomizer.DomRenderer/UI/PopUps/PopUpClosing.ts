/** The state of a popover that closes. */
export const ClosedState = "closed";

/** The key that closes a pop-up. */
export const CloseKey = "Escape";

/** Whether the event happened outside the element. */
export function IsOutside(event: Event, element: Element | null | undefined): boolean {
    return event.target instanceof Node && element?.contains(event.target) !== true;
}