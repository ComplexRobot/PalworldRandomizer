import type { ILength } from "./ILength.ts";

/** A rectangle in an area. */
export interface IPlace {
    /** The distance from the left edge of the area. */
    readonly Left: ILength;

    /** The distance from the top edge of the area. */
    readonly Top: ILength;

    /** The width of the rectangle. */
    readonly Width: ILength;

    /** The height of the rectangle. */
    readonly Height: ILength;
}