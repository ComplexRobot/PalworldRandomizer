import type { ITabState } from "./ITabState.ts";

/** Whether the tab of the number is open, which neither a closed tab nor a missing one is. */
export function IsOpen(state: ITabState, id: number): boolean {
    return state.Tabs.some(tab => tab.Id === id) && !state.ClosedIds.includes(id);
}