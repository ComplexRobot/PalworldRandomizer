import type { Area } from "../Shared/Area.ts";

/** The areas that the drag of a tab goes by, as they lie in the window now. */
export interface IDragAreas {
    /** The area of the window. */
    readonly Window: Area;

    /** The area of the strip. */
    readonly Strip: Area;

    /** The areas of all entries of the strip in their order, of which the plus is the last. */
    readonly Entries: readonly Area[];
}