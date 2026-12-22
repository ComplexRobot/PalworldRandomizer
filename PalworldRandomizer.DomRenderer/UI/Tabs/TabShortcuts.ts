import type { Shortcuts } from "../Shortcuts/Shortcuts.ts";
import type { ITabCommands } from "./ITabCommands.ts";

/** The number of digit keys that select a tab by its place, from 1 up. */
const _digitCount = 9;

/** The chords that select the next and the previous tab on a Mac beside those of every system. */
const _macNeighborChords = { Next: "Shift+Meta+BracketRight", Previous: "Shift+Meta+BracketLeft" } as const;

/**
 * The shortcuts of the tabs. The Command key of a Mac and the Control key of every other system add, close and bring
 * back a tab and select one by its place. Control+Tab and Control+Shift+Tab go from tab to tab on every system.
 */
export function TabShortcuts(tabs: ITabCommands, isMac: boolean): Shortcuts {
    const modifier = isMac ? "Meta" : "Control";
    const shiftModifier = isMac ? "Shift+Meta" : "Control+Shift";
    /** Selects the next tab. */
    const selectNext = (): void => {
        tabs.SelectNext();
    };
    /** Selects the previous tab. */
    const selectPrevious = (): void => {
        tabs.SelectPrevious();
    };
    const digits = Array.from(Array(_digitCount).keys(), place => [`${modifier}+Digit${String(place + 1)}`, () => {
        tabs.SelectAt(place);
    }] as const);
    return new Map<string, () => void>([
        [`${modifier}+KeyT`, () => {
            tabs.Add();
        }],
        [`${modifier}+KeyW`, () => {
            tabs.Close();
        }],
        [`${shiftModifier}+KeyT`, () => {
            tabs.Restore();
        }],
        ...digits,
        ["Control+Tab", selectNext],
        ["Control+Shift+Tab", selectPrevious],
        ...isMac ? [[_macNeighborChords.Next, selectNext], [_macNeighborChords.Previous, selectPrevious]] as const : [],
    ]);
}