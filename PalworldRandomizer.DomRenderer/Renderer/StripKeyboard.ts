import type { IDrawing } from "./IDrawing.ts";
import { AccessibleRoleAttribute, ElementOf, ShapeSelector, TabRole } from "./NodeElements.ts";

/** Gives the place among the tabs that a key moves the focus to, from the place of the focused tab and their count. */
type FocusMove = (place: number, count: number) => number;

/** The selector of the tab in an entry of a tab strip. */
export const TabSelector = `[${AccessibleRoleAttribute}=${TabRole}]`;

/** The selector of the buttons in an entry, the first of which is the tab, the Undo item or the plus. */
const _buttonSelector = "button";

/** The selector of an entry. */
const _entrySelector = ShapeSelector(["StripEntry"]);

/** The selector of the close button in the entry of a tab. */
const _closeButtonSelector = ShapeSelector(["Button"]);

/** The key that closes the focused tab. */
const _closeKey = "Delete";

/** The move of the focus by each key that moves it, where the place -1 is that of the last tab. */
const _focusMoves: ReadonlyMap<string, FocusMove> = new Map<string, FocusMove>([
    ["ArrowLeft", place => place - 1], ["ArrowRight", (place, count) => (place + 1) % count],
    ["Home", () => 0], ["End", () => -1],
]);

/** Whether a modifier key is held during the keyboard event. */
function HoldsModifier(event: KeyboardEvent): boolean {
    return event.ctrlKey || event.shiftKey || event.altKey || event.metaKey;
}

/** Clicks the close button in the entry of the tab. */
function Close(tab: HTMLElement): void {
    tab.closest(_entrySelector)?.querySelector<HTMLElement>(_closeButtonSelector)?.click();
}

/**
 * Moves the focus from the focused tab of the strip or closes that tab, as the pressed key asks. Leaves alone a key
 * whose default action was canceled, which presentation takes, a key with a modifier key held and a key pressed on any
 * other control. A key held down closes one tab.
 */
function OnKeyDown(strip: HTMLElement, event: KeyboardEvent): void {
    const tabs = Array.from(strip.querySelectorAll<HTMLElement>(TabSelector));
    const place = tabs.findIndex(tab => tab === event.target);
    const focused = tabs[place];

    if (focused === undefined || event.defaultPrevented || HoldsModifier(event)) {
        return;
    }

    const move = _focusMoves.get(event.key);

    if (move !== undefined) {
        event.preventDefault();
        tabs.at(move(place, tabs.length))?.focus();
    } else if (event.key === _closeKey && !event.repeat) {
        event.preventDefault();
        Close(focused);
    }
}

/**
 * Listens on the tab strip for the keys of the tabs pattern of the WAI-ARIA Authoring Practices. The Left and Right
 * arrow keys move the focus from tab to tab and round the ends, Home and End to the first and the last tab, and Delete
 * clicks the close button of the focused tab. The focus does not select a tab, since presentation draws the page of a
 * tab only once the tab is selected. The browser clicks the focused button on Enter and Space.
 */
export function ListenToKeys(drawing: IDrawing, node: number): void {
    const strip = ElementOf(drawing, node);
    drawing.Nodes.Listen(node, "keydown", event => {
        OnKeyDown(strip, event);
    });
}

/**
 * Moves the focus near the place of the entry that had it and left the entries: to the first tab from the place on,
 * else to the last tab before the place, else to the control that took the place. Leaves the focus alone when the last
 * press was of a pointer.
 */
export function FocusNear(drawing: IDrawing, entries: readonly number[], place: number): void {
    if (drawing.Input.PointerPressedLast) {
        return;
    }

    const controls = entries.map(entry => ElementOf(drawing, entry).querySelector<HTMLElement>(_buttonSelector));
    /** Whether the control is a tab. */
    const isTab = (control: HTMLElement | null): boolean => control?.matches(TabSelector) ?? false;
    const neighbor = controls.slice(place).find(isTab) ?? controls.slice(0, place).findLast(isTab) ?? controls[place];
    neighbor?.focus({ focusVisible: true });
}