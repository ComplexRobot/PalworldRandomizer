/**
 * A length in an area whose size is unknown: a share of the area plus the width of some strips, less the space for a
 * border where it ends at one.
 */
export interface ILength {
    /** The share of the width or height of the area. */
    readonly Share: number;

    /** How many times the width of a strip comes on top, below 0 for less than the share. */
    readonly Strips: number;

    /** Whether the length ends before a border, whose width is then taken from it. */
    readonly EndsAtBorder?: boolean;
}