import type { Arrangement } from "../Docking/Arrangement.ts";
import { PutAtEdge } from "../Docking/ArrangementRules.ts";
import type { Edge } from "../Docking/Edge.ts";
import { WithOpenSizes } from "../Docking/OpenSizes.ts";
import { IsDocked, OpenArrangement, TabPartName, WithoutTab } from "./DockedTabs.ts";
import type { ITabState } from "./ITabState.ts";
import { OpenTabs, SelectTab, WithMiddleTab } from "./TabRules.ts";

/** The share of the width or height of the page area, as the user sees it, that a tab takes when it docks. */
const _dockedShare = 1 / 3;

/**
 * Docks the open tab of the number at the edge of the window, outside the tabs that are docked there already. The
 * selected tab stays selected. A closed docked tab keeps its place and takes none of the room that the open ones share.
 * Changes nothing for a tab that is not open.
 */
export function DockTab(state: ITabState, id: number, edge: Edge): ITabState {
    const tab = OpenTabs(state).find(open => open.Id === id);

    if (tab === undefined) {
        return state;
    }

    /** The arrangement with the tab at the edge. */
    function WithDocked(arrangement: Arrangement): Arrangement {
        return PutAtEdge(arrangement, TabPartName(id), edge, _dockedShare);
    }

    const others: ITabState = { ...state, Arrangement: WithoutTab(state.Arrangement, id) };
    const arrangement = WithOpenSizes(WithDocked(others.Arrangement), WithDocked(OpenArrangement(others)));
    return WithMiddleTab({ ...state, Arrangement: arrangement }, state.Tabs.indexOf(tab) + 1);
}

/**
 * Brings the docked tab of the number back to the middle and selects it, so that the middle shows its page. Changes
 * nothing for a tab that is closed or not docked.
 */
export function UndockTab(state: ITabState, id: number): ITabState {
    return IsDocked(state, id) && !state.ClosedIds.includes(id)
        ? SelectTab({ ...state, Arrangement: WithoutTab(state.Arrangement, id) }, id) : state;
}