import type { PageName } from "../Pages/PageName.ts";
import type { ITabState } from "./ITabState.ts";
import { AddTab, OpenPage, OpenTabs, SelectTab } from "./TabRules.ts";

/** The page that the settings button opens. */
const _settingsPage: PageName = "Settings";

/** Selects the first open tab that shows the Settings page, or adds one after the others when none does. */
export function OpenSettings(state: ITabState): ITabState {
    const open = OpenTabs(state).find(tab => tab.Page.Name === _settingsPage);

    if (open !== undefined) {
        return SelectTab(state, open.Id);
    }

    const added = AddTab(state);
    return OpenPage(added, added.SelectedId, _settingsPage);
}