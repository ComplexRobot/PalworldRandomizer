/** The event of a double click, which follows its second click. */
const _doubleClick = "dblclick";

/** The events of a press of a mouse button and of the click that it ends in. */
const _clickEvents = ["mousedown", "click", _doubleClick] as const;

/** The most clicks that a mouse event counts at the first press of a series. */
const _firstClick = 1;

/** The button of the strip that holds the target of the event, or null when none does. */
function ButtonOf(strip: Element, target: EventTarget | null): Element | null {
    return target instanceof Element && strip.contains(target) ? target.closest("button") : null;
}

/** Whether the button has left the page or the place where it lay before. */
function HasLeft(button: Element, before: DOMRect): boolean {
    const now = button.getBoundingClientRect();
    return !button.isConnected || now.x !== before.x || now.y !== before.y;
}

/**
 * Drops each later press of a double click that misses the button of the strip pressed before it, when that button has
 * left its place. The press on the X of a tab takes the X away, and the press on the plus moves the plus. The later
 * press lands on whatever then lies under the pointer, in the strip or in the page. When the button still lies in its
 * place, the user moved the pointer, and the later press acts, but the two are no double click. Forgets the button when
 * the window loses the focus, because macOS keeps the first click into a window from the page. Returns a function that
 * ends it.
 */
export function DropStrayClicks(strip: Element): () => void {
    let pressed: { readonly Button: Element; readonly Place: DOMRect } | null = null;

    /** Notes the button of a press, and drops an event that misses the button of the press before it. */
    function Take(event: MouseEvent): void {
        const button = ButtonOf(strip, event.target);
        const isLater = event.detail > _firstClick;

        if (isLater && pressed !== null && pressed.Button !== button
            && (event.type === _doubleClick || HasLeft(pressed.Button, pressed.Place))) {
            event.preventDefault();
            event.stopPropagation();
        } else if (event.type === "mousedown" && (button !== null || !isLater)) {
            pressed = button === null ? null : { Button: button, Place: button.getBoundingClientRect() };
        }
    }

    /** Forgets the button. */
    function Forget(): void {
        pressed = null;
    }

    _clickEvents.forEach(name => {
        window.addEventListener(name, Take, { capture: true });
    });
    window.addEventListener("blur", Forget);
    return () => {
        _clickEvents.forEach(name => {
            window.removeEventListener(name, Take, { capture: true });
        });
        window.removeEventListener("blur", Forget);
    };
}