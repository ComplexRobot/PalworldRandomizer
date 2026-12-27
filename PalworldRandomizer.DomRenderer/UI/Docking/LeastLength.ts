import { StripSize } from "./AreaMeasures.ts";
import type { Arrangement } from "./Arrangement.ts";
import { IsHidden, StripCount } from "./ArrangementRules.ts";
import type { Direction } from "./Direction.ts";
import type { IAreaMeasures } from "./IAreaMeasures.ts";
import { Total } from "./Lengths.ts";

/**
 * The length in rem at which each open part of the open area can have its least length. In a row or a column of the
 * same direction, the parts and the strips of the hidden ones follow each other.
 */
export function LeastLength(area: Arrangement, direction: Direction, measures: IAreaMeasures): number {
    if (area.Kind === "Part") {
        return measures.LeastPart;
    }

    const least = area.Areas.filter(inner => !IsHidden(inner)).map(inner => LeastLength(inner, direction, measures));
    return area.Kind === direction ? Total(least) + StripCount(area.Areas) * StripSize : Math.max(...least);
}