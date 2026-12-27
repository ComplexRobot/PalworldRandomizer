import type { Arrangement } from "./Arrangement.ts";
import { PartNames } from "./ArrangementRules.ts";
import { Axes, type Direction } from "./Direction.ts";
import type { IPlace } from "./IPlace.ts";
import { Difference, NoLength, Sum } from "./Lengths.ts";
import { PartPlace } from "./PartPlaces.ts";

/**
 * The place of an area of the whole arrangement, which goes from the top left corner of its first part to the bottom
 * right corner of its last one.
 */
export function AreaPlace(whole: Arrangement, area: Arrangement): IPlace {
    const places = PartNames(area).map(name => PartPlace(whole, name).Place);
    const [first, last] = [places.at(0), places.at(-1)];

    if (first === undefined || last === undefined) {
        throw new Error("The area has no parts.");
    }

    return {
        Left: first.Left,
        Top: first.Top,
        Width: Difference(Sum(last.Left, last.Width), first.Left),
        Height: Difference(Sum(last.Top, last.Height), first.Top),
    };
}

/** The line at which the place ends in the direction: at its right side for a row, or at its bottom for a column. */
export function EndOfPlace(place: IPlace, direction: Direction): IPlace {
    const { Start: start, Length: length } = Axes[direction];
    return { ...place, [start]: Sum(place[start], place[length]), [length]: NoLength };
}