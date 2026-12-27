import type { Arrangement } from "../Docking/Arrangement.ts";
import type { PageName } from "../Pages/PageName.ts";
import type { ITab } from "./ITab.ts";

/** The tabs of the window. */
export interface ITabState {
    /** The tabs in the order of the strip, with those that closed and can still come back. */
    readonly Tabs: readonly ITab[];

    /** The numbers of the tabs that closed and can still come back, in the order in which they closed. */
    readonly ClosedIds: readonly number[];

    /** The number of the selected tab. */
    readonly SelectedId: number;

    /** The numbers of all tabs in the order in which they were last in use, so that the selected one comes last. */
    readonly UsedIds: readonly number[];

    /**
     * How the middle and the docked tabs share the page area. DockedTabs.ts names its parts. A docked tab that closed
     * keeps its part while it can still come back, so that it comes back to its place and size.
     */
    readonly Arrangement: Arrangement;

    /**
     * How often a selection called for the page of its tab, also when the tab was the selected one already, so that the
     * page comes into view each time. A selection that leaves the window in place does not count.
     */
    readonly PageCalls: number;

    /** The arrangement that the user last gave each page in any tab. It holds no page that the user never arranged. */
    readonly LastArrangements: Readonly<Partial<Record<PageName, Arrangement>>>;

    /** The number of the next new tab. */
    readonly NextId: number;
}