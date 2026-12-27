import type { Arrangement } from "./Arrangement.ts";
import { BorderSides } from "./Borders.ts";
import type { IPlace } from "./IPlace.ts";
import { PartPlace } from "./PartPlaces.ts";

/**
 * The place of the part of the name, or of its strip, in the arrangement. An open part ends before the borders at its
 * sides, so that no border covers a scroll bar.
 */
export function PlaceBesideBorders(arrangement: Arrangement, part: string): IPlace {
    const { Place: place } = PartPlace(arrangement, part);
    const sides = BorderSides(arrangement, part);
    return {
        ...place,
        Width: { ...place.Width, EndsAtBorder: sides.includes("Right") },
        Height: { ...place.Height, EndsAtBorder: sides.includes("Bottom") },
    };
}