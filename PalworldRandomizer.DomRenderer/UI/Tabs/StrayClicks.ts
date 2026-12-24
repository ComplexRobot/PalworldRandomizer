/** The events of a press of a mouse button and of the click that it ends in. */
const _clickEvents = ["mousedown", "click", "dblclick"] as const;

/** The most clicks that a mouse event counts at the first press of a series. */
const _firstClick = 1;

/**
 * Drops each later press of a double click whose first press took the pressed control out of the strip, as the press on
 * the X of a tab does. The later press lands on whatever then lies under the pointer. Returns a function that ends it.
 */
export function DropStrayClicks(strip: Element): () => void {
    let pressed: Node | null = null;

    /** Notes the control of a first press, and drops an event of a later one when that control has left. */
    function Take(event: MouseEvent): void {
        if (event.type === "mousedown" && event.detail <= _firstClick) {
            pressed = event.target instanceof Node && strip.contains(event.target) ? event.target : null;
        } else if (event.detail > _firstClick && pressed?.isConnected === false) {
            event.preventDefault();
            event.stopPropagation();
        }
    }

    _clickEvents.forEach(name => {
        window.addEventListener(name, Take, { capture: true });
    });
    return () => {
        _clickEvents.forEach(name => {
            window.removeEventListener(name, Take, { capture: true });
        });
    };
}