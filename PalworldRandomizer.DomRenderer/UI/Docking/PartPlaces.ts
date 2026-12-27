import type { Arrangement } from "./Arrangement.ts";
import { IsHidden, PartNames, SetHidden } from "./ArrangementRules.ts";
import type { ILength } from "./ILength.ts";
import type { IPartPlace } from "./IPartPlace.ts";
import type { IPlace } from "./IPlace.ts";

/** The way in which areas follow each other. */
type Direction = Exclude<Arrangement["Kind"], "Part">;

/** No length. */
const _none: ILength = { Share: 0, Strips: 0 };

/** The whole width or height of the area. */
const _whole: ILength = { Share: 1, Strips: 0 };

/** The width of an upright strip, which is the height of a low one. */
const _strip: ILength = { Share: 0, Strips: 1 };

/** The sum of the lengths. */
function Sum(first: ILength, second: ILength): ILength {
    return { Share: first.Share + second.Share, Strips: first.Strips + second.Strips };
}

/** The part of the length that the factor gives. */
function Scaled(length: ILength, factor: number): ILength {
    return { Share: length.Share * factor, Strips: length.Strips * factor };
}

/** Each item with its place, when the items follow each other in the place, each as long as the function says. */
function InTurn<Item>(items: readonly Item[], place: IPlace, direction: Direction,
    lengthOf: (item: Item) => ILength): readonly (readonly [Item, IPlace])[] {
    return items.map((item, index) => {
        const length = lengthOf(item);
        const before = items.slice(0, index).map(lengthOf).reduce(Sum, _none);
        const itemPlace: IPlace = direction === "Row"
            ? { ...place, Left: Sum(place.Left, before), Width: length }
            : { ...place, Top: Sum(place.Top, before), Height: length };
        return [item, itemPlace] as const;
    });
}

/**
 * The places of the strips of the parts, all of them hidden, that share the place of one strip in a row or a column. In
 * a row, that strip is upright, and the strips of several parts stand one below the other in it.
 */
function StripPlaces(parts: readonly string[], place: IPlace, direction: Direction): readonly IPartPlace[] {
    const isUpright = direction === "Row";
    const length = Scaled(isUpright ? place.Height : place.Width, 1 / parts.length);
    return InTurn(parts, place, isUpright ? "Column" : "Row", () => length)
        .map(([part, stripPlace]) => ({ Part: part, Place: stripPlace, Strip: isUpright ? "Upright" : "Low" }));
}

/**
 * The places of the parts of the arrangement that fills the place. In a row or column, an area whose parts are all
 * hidden is as long as a strip is wide, and the other areas divide the rest by their shares.
 */
function PlacesIn(arrangement: Arrangement, place: IPlace): readonly IPartPlace[] {
    if (arrangement.Kind === "Part") {
        return [{ Part: arrangement.Part, Place: place, Strip: null }];
    }

    const { Kind: direction, Areas: areas } = arrangement;
    const open = areas.filter(area => !IsHidden(area));
    const strips: ILength = { Share: 0, Strips: open.length - areas.length };
    const rest = Sum(direction === "Row" ? place.Width : place.Height, strips);
    const openShare = open.reduce((sum, area) => sum + area.Share, 0);
    return InTurn(areas, place, direction, area => IsHidden(area) ? _strip : Scaled(rest, area.Share / openShare))
        .flatMap(([area, areaPlace]) => IsHidden(area)
            ? StripPlaces(PartNames(area), areaPlace, direction) : PlacesIn(area, areaPlace));
}

/** The place of the part of the name in the arrangement. Throws when the arrangement does not hold it. */
export function PartPlace(arrangement: Arrangement, part: string): IPartPlace {
    const found = PlacesIn(arrangement, { Left: _none, Top: _none, Width: _whole, Height: _whole })
        .find(place => place.Part === part);

    if (found === undefined) {
        throw new Error(`The arrangement has no part with the name ${part}.`);
    }

    return found;
}

/** The place that the part of the name has while it is open, also when it is hidden now. */
export function OpenPlace(arrangement: Arrangement, part: string): IPlace {
    return PartPlace(SetHidden(arrangement, part, false), part).Place;
}