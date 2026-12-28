import { CurrentCategory, OpenCategory } from "../Settings/CategoryRules.ts";
import { SettingsCategories } from "../Settings/SettingsCategory.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { OpenTabs } from "../Tabs/TabRules.ts";

/**
 * Shows the category Setup of the Settings page, or changes nothing when the selected tab shows it already. The only
 * tab shows it while its New Tab page is as at the start, and otherwise the tab that the settings button would select
 * or add.
 */
export function OpenSetup(tabs: ITabCommands): void {
    const state = tabs.State.getState();
    const [first, ...others] = OpenTabs(state);
    const selected = state.Tabs.find(tab => tab.Id === state.SelectedId)?.Page;

    if (selected?.Name === "Settings" && CurrentCategory(SettingsCategories, selected.History) === "Setup") {
        return;
    }

    if (first?.Page.Name === "NewTab" && first.SearchText === "" && others.length === 0) {
        tabs.OpenPage(first.Id, "Settings");
        return;
    }

    tabs.OpenSettings();
    tabs.ChangeHistory(tabs.State.getState().SelectedId, OpenCategory("Setup"));
}