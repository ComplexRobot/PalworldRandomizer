import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { Visit } from "./HistoryRules.ts";

/** Has the page of tab 1 visit an entry with each of the texts, one after the other. */
export function VisitEach(tabs: ITabCommands, texts: readonly string[]): void {
    texts.forEach(text => {
        tabs.ChangeHistory(1, history => Visit(history, { Text: text }));
    });
}

/** The text of the current entry of the page of the selected tab. */
export function CurrentText(tabs: ITabCommands): string | null {
    return SelectedTab(tabs.State.getState()).Page.History.Current.Text;
}