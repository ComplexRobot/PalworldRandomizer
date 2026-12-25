import { BackButtonChord, ForwardButtonChord, type Shortcuts } from "../Shortcuts/Shortcuts.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { CanGoBack, CanGoForward, GoBack, GoForward } from "./HistoryRules.ts";

/** The chords that go back on every system: the Back key and the back button of a mouse. */
const _backChords: readonly string[] = ["BrowserBack", BackButtonChord];

/** The chords that go forward on every system: the Forward key and the forward button of a mouse. */
const _forwardChords: readonly string[] = ["BrowserForward", ForwardButtonChord];

/**
 * The shortcuts that go back and forward in the history of the page of the selected tab, of which only those act whose
 * way leads to an entry. Command and a bracket do so on a Mac, where Option and an arrow move the caret by a word, and
 * Alt and an arrow on every other system.
 */
export function HistoryShortcuts(tabs: ITabCommands, isMac: boolean): Shortcuts {
    const { Id: id, Page: page } = SelectedTab(tabs.State.getState());
    const back = CanGoBack(page.History) ? [isMac ? "Meta+BracketLeft" : "Alt+ArrowLeft", ..._backChords] : [];
    const forward = CanGoForward(page.History)
        ? [isMac ? "Meta+BracketRight" : "Alt+ArrowRight", ..._forwardChords] : [];
    return new Map<string, () => void>([
        ...back.map(chord => [chord, () => {
            tabs.ChangeHistory(id, GoBack);
        }] as const),
        ...forward.map(chord => [chord, () => {
            tabs.ChangeHistory(id, GoForward);
        }] as const),
    ]);
}