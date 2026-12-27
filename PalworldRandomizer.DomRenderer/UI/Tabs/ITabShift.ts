/** How far the dragged tab shows from its place in the strip. */
export interface ITabShift {
    /** The place of the tab among the entries of the strip, counted from 0, before the drag moved it there. */
    readonly Place: number;

    /** How far the tab shows to the right of its place, in pixels, below 0 for the left. */
    readonly Left: number;

    /** How far the tab shows below its place, in pixels, below 0 for above. */
    readonly Top: number;
}