import { PutAtEdge } from "../Docking/ArrangementRules.ts";
import type { Edge } from "../Docking/Edge.ts";
import { IsDocked, TabPartName, WithoutTab } from "./DockedTabs.ts";
import type { ITabState } from "./ITabState.ts";
import { OpenTabs, SelectTab, WithMiddleTab } from "./TabRules.ts";

/** The share of the width or height of the page area that a tab takes when it docks. */
const _dockedShare = 1 / 3;

/**
 * Docks the open tab of the number at the edge of the window, outside the tabs that are docked there already. The
 * selected tab stays selected. Changes nothing for a tab that is not open.
 */
export function DockTab(state: ITabState, id: number, edge: Edge): ITabState {
    const tab = OpenTabs(state).find(open => open.Id === id);

    if (tab === undefined) {
        return state;
    }

    const others = WithoutTab(state.Arrangement, id);
    const docked: ITabState = { ...state, Arrangement: PutAtEdge(others, TabPartName(id), edge, _dockedShare) };
    return WithMiddleTab(docked, state.Tabs.indexOf(tab) + 1);
}

/**
 * Brings the docked tab of the number back to the middle and selects it, so that the middle shows its page. Changes
 * nothing for a tab that is closed or not docked.
 */
export function UndockTab(state: ITabState, id: number): ITabState {
    return IsDocked(state, id) && !state.ClosedIds.includes(id)
        ? SelectTab({ ...state, Arrangement: WithoutTab(state.Arrangement, id) }, id) : state;
}