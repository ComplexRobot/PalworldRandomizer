import type { DropSpot } from "./DropSpot.ts";

/** What a release of the pointer does with the dragged tab while the pointer is over the pages. */
export interface IDropTarget {
    /** The number of the dragged tab. */
    readonly TabId: number;

    /** Where the tab goes. */
    readonly Spot: DropSpot;
}