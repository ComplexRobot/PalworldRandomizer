/** The events of a press of a mouse button and of the click that it ends in. */
const _clickEvents = ["mousedown", "click", "dblclick"] as const;

/** The most clicks that a mouse event counts at the first press of a series. */
const _firstClick = 1;

/** The button of the strip that holds the target of the event, or null when none does. */
function ButtonOf(strip: Element, target: EventTarget | null): Element | null {
    return target instanceof Element && strip.contains(target) ? target.closest("button") : null;
}

/**
 * Drops each later press of a double click that misses the button of the strip on which the first press fell. The first
 * press took that button away, as the press on the X of a tab does, or moved it, as the press on the plus does. The
 * later press lands on whatever then lies under the pointer, in the strip or in the page. Returns a function that ends
 * it.
 */
export function DropStrayClicks(strip: Element): () => void {
    let pressed: Element | null = null;

    /** Notes the button of a first press, and drops an event of a later one that misses that button. */
    function Take(event: MouseEvent): void {
        if (event.type === "mousedown" && event.detail <= _firstClick) {
            pressed = ButtonOf(strip, event.target);
        } else if (event.detail > _firstClick && pressed !== null && pressed !== ButtonOf(strip, event.target)) {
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