import type { ArrangementChange } from "../Docking/ArrangementChange.ts";
import { WithOpenSizes } from "../Docking/OpenSizes.ts";
import { OpenArrangement } from "./DockedTabs.ts";
import type { ITabState } from "./ITabState.ts";

/**
 * Makes the change to the sizes in the arrangement of the pages that show. A docked tab that closed keeps its place and
 * its size, with which it can still come back. A change that returns the same arrangement changes nothing.
 */
export function ChangePageSizes(state: ITabState, change: ArrangementChange): ITabState {
    const open = OpenArrangement(state);
    const changed = change(open);
    return changed === open ? state : { ...state, Arrangement: WithOpenSizes(state.Arrangement, changed) };
}