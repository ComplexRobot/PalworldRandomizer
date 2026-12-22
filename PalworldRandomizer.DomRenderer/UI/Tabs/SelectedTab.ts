import type { ITab } from "./ITab.ts";
import type { ITabState } from "./ITabState.ts";

/** The selected tab. Throws when the state does not hold it. */
export function SelectedTab(state: ITabState): ITab {
    const selected = state.Tabs.find(tab => tab.Id === state.SelectedId);

    if (selected === undefined) {
        throw new Error(`No tab has the number ${String(state.SelectedId)} of the selected tab.`);
    }

    return selected;
}