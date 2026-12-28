import { HasModifier } from "../Shortcuts/KeyPress.ts";
import { ScrollWindowTo } from "./ScrollWindowTo.ts";
import { WatchEvents } from "./WatchEvents.ts";

/** How many rows each key moves the focus down, below 0 for up. */
const _rowSteps: ReadonlyMap<string, number> = new Map([["ArrowDown", 1], ["ArrowUp", -1]]);

/** The control to which the key press moves the focus from that of a row, or undefined when it moves none. */
function ControlAfterKey(list: HTMLElement, press: KeyboardEvent): HTMLElement | undefined {
    const step = HasModifier(press) ? undefined : _rowSteps.get(press.key);

    if (step === undefined) {
        return undefined;
    }

    const controls = Array.from(list.querySelectorAll<HTMLElement>("input:enabled"));
    return controls[controls.findIndex(control => control === press.target) + step];
}

/**
 * Gives the focus to the control and shows its whole row, or the control alone when the row is higher than the page.
 * Firefox does not scroll by itself to a control of which a part shows already.
 */
function FocusRow(control: HTMLElement): void {
    control.focus({ preventScroll: true });
    ScrollWindowTo(control.closest("li"));
    ScrollWindowTo(control);
}

/**
 * Has the Up and Down keys move the focus from the control of a row in the list to that of the next row that is not
 * disabled, until the returned call. Each row has one control. At an end of the list, the key scrolls the page.
 */
export function WatchRowKeys(list: HTMLElement): () => void {
    return WatchEvents(list, "keydown", press => {
        const control = ControlAfterKey(list, press);

        if (control !== undefined) {
            press.preventDefault();
            FocusRow(control);
        }
    });
}