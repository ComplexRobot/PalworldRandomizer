import type { Arrangement } from "./Arrangement.ts";
import { PartNames } from "./ArrangementRules.ts";
import type { ILength } from "./ILength.ts";
import type { IPlace } from "./IPlace.ts";
import { PartPlace } from "./PartPlaces.ts";

/** The first length and the second one as many times as the factor says. */
function Sum(first: ILength, second: ILength, factor: number): ILength {
    return { Share: first.Share + factor * second.Share, Strips: first.Strips + factor * second.Strips };
}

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
        Width: Sum(Sum(last.Left, last.Width, 1), first.Left, -1),
        Height: Sum(Sum(last.Top, last.Height, 1), first.Top, -1),
    };
}

/** The line at the right side of the place, or at its bottom. */
export function EndOfPlace(place: IPlace, side: "Right" | "Bottom"): IPlace {
    const none: ILength = { Share: 0, Strips: 0 };
    return side === "Right"
        ? { ...place, Left: Sum(place.Left, place.Width, 1), Width: none }
        : { ...place, Top: Sum(place.Top, place.Height, 1), Height: none };
}