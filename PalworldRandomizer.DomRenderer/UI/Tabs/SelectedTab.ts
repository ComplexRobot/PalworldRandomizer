import type { ITab } from "./ITab.ts";
import type { ITabState } from "./ITabState.ts";

/** The tab of the number. Throws when the state does not hold it. */
export function TabOf(state: ITabState, id: number): ITab {
    const found = state.Tabs.find(tab => tab.Id === id);

    if (found === undefined) {
        throw new Error(`No tab has the number ${String(id)}.`);
    }

    return found;
}

/** The selected tab. Throws when the state does not hold it. */
export function SelectedTab(state: ITabState): ITab {
    return TabOf(state, state.SelectedId);
}