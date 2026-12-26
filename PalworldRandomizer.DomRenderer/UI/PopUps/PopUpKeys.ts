import { PlaceAfter } from "../Shared/PlaceAfter.ts";
import type { KeyPress } from "../Shortcuts/KeyPress.ts";
import type { IPopUpRow } from "./IPopUpRow.ts";

/** The buttons of the rows of the list, in their order. */
export function RowButtons(list: Element | null): readonly HTMLElement[] {
    return Array.from(list?.querySelectorAll<HTMLElement>(":scope > button") ?? []);
}

/** The place of the row that has the focus when the list opens: that of the current choice, or else the first one. */
export function OpeningPlace(rows: readonly Pick<IPopUpRow, "IsCurrent">[]): number {
    return Math.max(rows.findIndex(row => row.IsCurrent ?? false), 0);
}

/** The step by which the key moves the focus, 1 for down and -1 for up, or null when it moves no focus. */
function StepOf(press: KeyPress): 1 | -1 | null {
    switch (press.key) {
        case "ArrowDown":
            return 1;
        case "ArrowUp":
            return -1;
        case "Tab":
            return press.shiftKey ? -1 : 1;
        default:
            return null;
    }
}

/**
 * The place of the row to which the key press moves the focus from the row at the place, or null when it moves none.
 * Down and Tab go to the next row, Up and Shift+Tab to the one before, round the ends and from the list itself, at -1.
 */
export function RowAfterKey(press: KeyPress, place: number, count: number): number | null {
    const step = press.ctrlKey || press.altKey || press.metaKey ? null : StepOf(press);
    return step === null ? null : PlaceAfter(step === 1 ? place : Math.max(place, 0), step, count);
}