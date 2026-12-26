import { ShortcutKey } from "../Shortcuts/KeyPress.ts";
import type { Shortcuts } from "../Shortcuts/Shortcuts.ts";
import type { ITabCommands } from "./ITabCommands.ts";

/** The number of digit keys that select a tab by its place, from 1 up. */
const _digitCount = 9;

/** The chords that select the next and the previous tab on every system. */
const _neighborChords = { Next: "Control+Tab", Previous: "Control+Shift+Tab" } as const;

/** The chords that select the next and the previous tab on a Mac beside those of every system. */
const _macNeighborChords = { Next: "Shift+Meta+BracketRight", Previous: "Shift+Meta+BracketLeft" } as const;

/** The chords that act again and again while their keys are held: those that go from tab to tab. */
export const RepeatedTabChords: ReadonlySet<string> =
    new Set([...Object.values(_neighborChords), ...Object.values(_macNeighborChords)]);

/** The chords that add a tab, close the selected one and bring back the tab closed last. */
export function TabChords(isMac: boolean): Readonly<Record<"Add" | "Close" | "Restore", string>> {
    const modifier = ShortcutKey(isMac);
    return {
        Add: `${modifier}+KeyT`,
        Close: `${modifier}+KeyW`,
        Restore: `${isMac ? "Shift+Meta" : "Control+Shift"}+KeyT`,
    };
}

/**
 * The shortcuts of the tabs. The Command key of a Mac and the Control key of every other system add, close and bring
 * back a tab and select one by its place. Control+Tab and Control+Shift+Tab go from tab to tab on every system. Firefox
 * on a Mac goes to another tab of its own on Shift+Command and a bracket, also when the page cancels them, so that the
 * app leaves these to it.
 */
export function TabShortcuts(tabs: ITabCommands, isMac: boolean, isFirefox: boolean): Shortcuts {
    const modifier = ShortcutKey(isMac);
    const chords = TabChords(isMac);

    /** Selects the next tab. */
    function SelectNext(): void {
        tabs.SelectNext();
    }

    /** Selects the previous tab. */
    function SelectPrevious(): void {
        tabs.SelectPrevious();
    }

    const digits = Array.from(Array(_digitCount).keys(), place => [`${modifier}+Digit${String(place + 1)}`, () => {
        tabs.SelectAt(place);
    }] as const);
    return new Map<string, () => void>([
        [chords.Add, () => {
            tabs.Add();
        }],
        [chords.Close, () => {
            tabs.Close();
        }],
        [chords.Restore, () => {
            tabs.Restore();
        }],
        ...digits,
        [_neighborChords.Next, SelectNext],
        [_neighborChords.Previous, SelectPrevious],
        ...isMac && !isFirefox
            ? [[_macNeighborChords.Next, SelectNext], [_macNeighborChords.Previous, SelectPrevious]] as const : [],
    ]);
}