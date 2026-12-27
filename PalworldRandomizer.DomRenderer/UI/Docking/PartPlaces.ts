import type { Arrangement } from "./Arrangement.ts";
import { IsHidden, PartNames, StripCount } from "./ArrangementRules.ts";
import type { Direction } from "./Direction.ts";
import type { ILength } from "./ILength.ts";
import type { IPartPlace } from "./IPartPlace.ts";
import type { IPlace } from "./IPlace.ts";
import { Difference, NoLength, Scaled, Sum, Total } from "./Lengths.ts";

/** The whole width or height of the area. */
const _whole: ILength = { Share: 1, Strips: 0 };

/** The width of an upright strip, which is the height of a low one. */
const _strip: ILength = { Share: 0, Strips: 1 };

/** Each item with its place, when the items follow each other in the place, each as long as the function says. */
function InTurn<Item>(items: readonly Item[], place: IPlace, direction: Direction,
    lengthOf: (item: Item) => ILength): readonly (readonly [Item, IPlace])[] {
    return items.map((item, index) => {
        const length = lengthOf(item);
        const before = items.slice(0, index).map(lengthOf).reduce((sum, next) => Sum(sum, next), NoLength);
        const itemPlace: IPlace = direction === "Row"
            ? { ...place, Left: Sum(place.Left, before), Width: length }
            : { ...place, Top: Sum(place.Top, before), Height: length };
        return [item, itemPlace] as const;
    });
}

/**
 * The places of the strips of the area, whose parts are all hidden, in a row or a column. Each part has a strip of its
 * own along the whole side: in a row an upright one, beside the one before it, and in a column a low one below it.
 */
function StripPlaces(area: Arrangement, place: IPlace, direction: Direction): readonly IPartPlace[] {
    const strip = direction === "Row" ? "Upright" : "Low";
    return InTurn(PartNames(area), place, direction, () => _strip)
        .map(([part, stripPlace]) => ({ Part: part, Place: stripPlace, Strip: strip }));
}

/**
 * The places of the parts of the arrangement that fills the place. In a row or column, the strips of the hidden parts
 * keep their width, and the areas with an open part divide the rest by their shares.
 */
function PlacesIn(arrangement: Arrangement, place: IPlace): readonly IPartPlace[] {
    if (arrangement.Kind === "Part") {
        return [{ Part: arrangement.Part, Place: place, Strip: null }];
    }

    const { Kind: direction, Areas: areas } = arrangement;
    const rest = Difference(direction === "Row" ? place.Width : place.Height, Scaled(_strip, StripCount(areas)));
    const openShare = Total(areas.filter(area => !IsHidden(area)).map(area => area.Share));

    /** The length of the area in the row or the column. */
    function LengthOf(area: Arrangement): ILength {
        return IsHidden(area) ? Scaled(_strip, StripCount([area])) : Scaled(rest, area.Share / openShare);
    }

    return InTurn(areas, place, direction, LengthOf).flatMap(([area, areaPlace]) =>
        IsHidden(area) ? StripPlaces(area, areaPlace, direction) : PlacesIn(area, areaPlace));
}

/** The place of the part of the name in the arrangement. Throws when the arrangement does not hold it. */
export function PartPlace(arrangement: Arrangement, part: string): IPartPlace {
    const found = PlacesIn(arrangement, { Left: NoLength, Top: NoLength, Width: _whole, Height: _whole })
        .find(place => place.Part === part);

    if (found === undefined) {
        throw new Error(`The arrangement has no part with the name ${part}.`);
    }

    return found;
}