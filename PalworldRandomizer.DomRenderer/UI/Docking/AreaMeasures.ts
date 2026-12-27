import type { IAreaMeasures } from "./IAreaMeasures.ts";
import type { IAreaSize } from "./IAreaSize.ts";

/**
 * The least size at which a part is of use beside others, with the space for a border at its end. An area without room
 * for all its parts in this size is a small one.
 */
export const LeastPart: IAreaSize = { Width: 20, Height: 10 };

/** The width of an upright strip, which is the height of a low one, in rem. */
export const StripSize = 2;

/** The measures of an area of the size, across for a row and down for a column. */
export function MeasuresOf(size: IAreaSize, direction: "Row" | "Column"): IAreaMeasures {
    return direction === "Row"
        ? { Area: size.Width, LeastPart: LeastPart.Width, Strip: StripSize }
        : { Area: size.Height, LeastPart: LeastPart.Height, Strip: StripSize };
}