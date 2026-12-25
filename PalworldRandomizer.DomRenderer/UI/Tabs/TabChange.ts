import type { ITabState } from "./ITabState.ts";

/** A change of the tabs, which returns the same state when it changes nothing. */
export type TabChange = (state: ITabState) => ITabState;