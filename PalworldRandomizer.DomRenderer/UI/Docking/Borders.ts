import { AreaPlace, EndOfPlace } from "./AreaPlace.ts";
import type { Arrangement } from "./Arrangement.ts";
import { IsHidden } from "./ArrangementRules.ts";
import { Axes, type Direction } from "./Direction.ts";
import type { Edge } from "./Edge.ts";
import type { IBorder } from "./IBorder.ts";

/** An open area of a row or a column. */
interface IOpenArea {
    /** The area. */
    readonly Area: Arrangement;

    /** The place of the area in the row or the column, counted from 0. */
    readonly Place: number;
}

/** The open ones of the areas of a row or a column with their places, in their order. */
function PlacedOpenAreas(areas: readonly Arrangement[]): readonly IOpenArea[] {
    return areas.map((area, place): IOpenArea => ({ Area: area, Place: place }))
        .filter(({ Area: area }) => !IsHidden(area));
}

/** The names of the open parts of the arrangement. */
function OpenPartNames(arrangement: Arrangement): readonly string[] {
    if (arrangement.Kind === "Part") {
        return arrangement.IsHidden ? [] : [arrangement.Name];
    }

    return arrangement.Areas.flatMap(OpenPartNames);
}

/** The names of the open parts that end where the area ends in the direction. */
function PartsAtEnd(area: Arrangement, direction: Direction): readonly string[] {
    if (area.Kind === "Part") {
        return OpenPartNames(area);
    }

    const ending = area.Kind === direction ? area.Areas.slice(-1) : area.Areas;
    return ending.flatMap(inner => PartsAtEnd(inner, direction));
}

/**
 * The border between the open neighbors, which stand next to each other or with strips between them in the row or the
 * column to which the path leads in the whole arrangement.
 */
function BorderBetween(whole: Arrangement, path: readonly number[], direction: Direction, before: IOpenArea,
    after: IOpenArea): IBorder {
    return {
        Path: path,
        Direction: direction,
        Before: before.Place,
        After: after.Place,
        PartsBefore: OpenPartNames(before.Area),
        PartsAtBorder: PartsAtEnd(before.Area, direction),
        Place: EndOfPlace(AreaPlace(whole, before.Area), direction),
    };
}

/** The borders in the area to which the path leads in the whole arrangement. */
function BordersIn(whole: Arrangement, area: Arrangement, path: readonly number[]): readonly IBorder[] {
    if (area.Kind === "Part") {
        return [];
    }

    const { Kind: direction, Areas: areas } = area;
    const open = PlacedOpenAreas(areas);
    const own = open.flatMap((before, index) => {
        const after = open[index + 1];
        return after === undefined ? [] : [BorderBetween(whole, path, direction, before, after)];
    });
    return [...own, ...areas.flatMap((inner, place) => BordersIn(whole, inner, [...path, place]))];
}

/** The borders of the arrangement, each between two open neighbors. */
export function BordersOf(arrangement: Arrangement): readonly IBorder[] {
    return BordersIn(arrangement, arrangement, []);
}

/** The sides at which the part of the name stands at a border. */
export function BorderSides(arrangement: Arrangement, part: string): readonly Edge[] {
    return BordersOf(arrangement).filter(border => border.PartsAtBorder.includes(part))
        .map(border => Axes[border.Direction].End);
}