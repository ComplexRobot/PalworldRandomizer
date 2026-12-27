import type { ITabState } from "./ITabState.ts";
import type { TabChange } from "./TabChange.ts";
import { TabCommands } from "./TabCommands.ts";

/** Makes a window with the tabs 1, 2 and 3, of which 3 is selected. */
export function NewThreeTabs(): TabCommands {
    const tabs = new TabCommands();
    tabs.Add();
    tabs.Add();
    return tabs;
}

/** The numbers of all tabs of the strip, in their order. */
export function Ids(tabs: TabCommands): readonly number[] {
    return tabs.State.getState().Tabs.map(tab => tab.Id);
}

/** The change that applies the rule to the tab of the number or at the place. */
export function On(rule: (state: ITabState, tab: number) => ITabState, tab: number): TabChange {
    return state => rule(state, tab);
}

/** The state after the changes, one after the other, of a window with the tabs 1, 2 and 3, of which 3 is selected. */
export function After(...changes: readonly TabChange[]): ITabState {
    return changes.reduce((state, change) => change(state), NewThreeTabs().State.getState());
}