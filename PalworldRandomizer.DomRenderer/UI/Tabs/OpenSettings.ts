import type { PageName } from "../Pages/PageName.ts";
import type { ITabState } from "./ITabState.ts";
import { AddTab, OpenPage, SelectTab } from "./TabRules.ts";

/** The page that the settings button opens. */
const _settingsPage: PageName = "Settings";

/** Selects the first open tab that shows the Settings page, or adds one after the others when none does. */
export function OpenSettings(state: ITabState): ITabState {
    const open = state.Tabs.find(tab => tab.Page.Name === _settingsPage && !state.ClosedIds.includes(tab.Id));

    if (open !== undefined) {
        return SelectTab(state, open.Id);
    }

    const added = AddTab(state);
    return OpenPage(added, added.SelectedId, _settingsPage);
}