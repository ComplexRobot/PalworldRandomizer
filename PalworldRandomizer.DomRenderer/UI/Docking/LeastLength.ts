import type { Arrangement } from "./Arrangement.ts";
import { IsHidden } from "./ArrangementRules.ts";
import type { IAreaMeasures } from "./IAreaMeasures.ts";

/**
 * The length in rem at which each open part of the open area can have its least length. In a row or a column of the
 * same direction, the parts and the strips of the hidden ones follow each other.
 */
export function LeastLength(area: Arrangement, direction: "Row" | "Column", measures: IAreaMeasures): number {
    if (area.Kind === "Part") {
        return measures.LeastPart;
    }

    const open = area.Areas.filter(inner => !IsHidden(inner));
    const least = open.map(inner => LeastLength(inner, direction, measures));
    return area.Kind === direction
        ? least.reduce((sum, length) => sum + length, (area.Areas.length - open.length) * measures.Strip)
        : Math.max(...least);
}