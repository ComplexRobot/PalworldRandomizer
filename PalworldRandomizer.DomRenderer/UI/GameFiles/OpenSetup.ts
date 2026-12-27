import { OpenCategory } from "../Settings/CategoryRules.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { OpenTabs } from "../Tabs/TabRules.ts";

/**
 * Shows the category Setup of the Settings page. The only tab shows it while its New Tab page is as at the start, and
 * otherwise the tab that the settings button would select or add.
 */
export function OpenSetup(tabs: ITabCommands): void {
    const [first, ...others] = OpenTabs(tabs.State.getState());

    if (first?.Page.Name === "NewTab" && first.SearchText === "" && others.length === 0) {
        tabs.OpenPage(first.Id, "Settings");
        return;
    }

    tabs.OpenSettings();
    tabs.ChangeHistory(tabs.State.getState().SelectedId, OpenCategory("Setup"));
}