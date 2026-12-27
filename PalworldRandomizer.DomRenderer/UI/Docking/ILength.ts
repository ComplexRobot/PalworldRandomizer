/** A length in an area whose size is unknown: a share of the area plus the width of some strips. */
export interface ILength {
    /** The share of the width or height of the area. */
    readonly Share: number;

    /** How many times the width of a strip comes on top, below 0 for less than the share. */
    readonly Strips: number;
}