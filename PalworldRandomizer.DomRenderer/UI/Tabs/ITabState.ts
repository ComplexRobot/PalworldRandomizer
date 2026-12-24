import type { ITab } from "./ITab.ts";

/** The tabs of the window. */
export interface ITabState {
    /** The tabs in the order of the strip, with those that closed and can still come back. */
    readonly Tabs: readonly ITab[];

    /** The numbers of the tabs that closed and can still come back, in the order in which they closed. */
    readonly ClosedIds: readonly number[];

    /** The number of the selected tab. */
    readonly SelectedId: number;

    /** How often a tab was selected, also the selected one again, so that its page comes into view each time. */
    readonly PageCalls: number;

    /** The number of the next new tab. */
    readonly NextId: number;
}