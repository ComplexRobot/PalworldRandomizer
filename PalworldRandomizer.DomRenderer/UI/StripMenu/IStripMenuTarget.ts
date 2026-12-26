import type { IPoint } from "../Shared/IPoint.ts";

/** What a context menu of the tab strip acts on and where it opens. */
export interface IStripMenuTarget {
    /** The point of the window at which the menu opens. */
    readonly Point: IPoint;

    /** The entry of the strip that the menu belongs to, or null on the empty space. */
    readonly Entry: Element | null;

    /** The number of the open or closed tab of the entry, or null on the plus and on the empty space. */
    readonly TabId: number | null;
}