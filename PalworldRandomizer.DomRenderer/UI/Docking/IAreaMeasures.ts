/** The lengths that decide how long parts are and how far a border can move, all across or all down, in rem. */
export interface IAreaMeasures {
    /** The length of the whole area that the arrangement fills. */
    readonly Area: number;

    /** The least length of an open part, with the space for a border at its end. */
    readonly LeastPart: number;

    /** The width of an upright strip, which is the height of a low one. */
    readonly Strip: number;
}