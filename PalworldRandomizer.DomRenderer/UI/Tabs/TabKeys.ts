import { PlaceAfter } from "../Shared/PlaceAfter.ts";
import { ChordOf, type KeyPress, ShortcutKey } from "../Shortcuts/KeyPress.ts";

/** The key that closes the tab with the focus. */
const _closeKey = "Delete";

/**
 * The places by which each chord moves the tab with the focus to the right, below 0 for the left. The chords hold the
 * Command key on a Mac and the Control key on every other system, as those of Chrome's own tabs do.
 */
function MoveChords(isMac: boolean): ReadonlyMap<string, number> {
    const modifier = ShortcutKey(isMac);
    return new Map([[`${modifier}+ArrowLeft`, -1], [`${modifier}+ArrowRight`, 1]]);
}

/** The chords that move the tab with the focus, as the attribute aria-keyshortcuts lists them. */
export function MoveShortcuts(isMac: boolean): string {
    return Array.from(MoveChords(isMac).keys()).join(" ");
}

/**
 * The places by which the key press moves the tab with the focus to the right, below 0 for the left, or null when it
 * moves no tab.
 */
export function MovedPlaces(press: KeyPress, isMac: boolean): number | null {
    return MoveChords(isMac).get(ChordOf(press)) ?? null;
}

/** Whether a modifier key is held with the key press. */
function HasModifier(press: KeyPress): boolean {
    return press.ctrlKey || press.shiftKey || press.altKey || press.metaKey;
}

/**
 * The place of the tab to which the key press moves the focus from the tab at the place, or null when it moves no
 * focus. Left and Right go round the ends, as in the tabs pattern of the WAI-ARIA Authoring Practices.
 */
export function FocusedPlace(press: KeyPress, place: number, count: number): number | null {
    if (HasModifier(press)) {
        return null;
    }

    switch (press.key) {
        case "ArrowLeft":
            return PlaceAfter(place, -1, count);
        case "ArrowRight":
            return PlaceAfter(place, 1, count);
        case "Home":
            return 0;
        case "End":
            return count - 1;
        default:
            return null;
    }
}

/** Whether the key press closes the tab with the focus. A key that is held down closes one tab alone. */
export function ClosesTab(press: KeyPress & Pick<KeyboardEvent, "repeat">): boolean {
    return press.key === _closeKey && !press.repeat && !HasModifier(press);
}