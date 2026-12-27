import type { Arrangement } from "./Arrangement.ts";
import type { Direction } from "./Direction.ts";
import { DirectionOf, type Edge, IsStart } from "./Edge.ts";
import { Total } from "./Lengths.ts";

/** An arrangement that is a part and no row or column. */
type ArrangedPart = Extract<Arrangement, { readonly Kind: "Part" }>;

/** The most that a part takes of a row or column that it joins, so that the others keep at least half of it. */
const _mostShare = 0.5;

/** The arrangement of the part of the name alone. */
export function PartAlone(part: string): Arrangement {
    return { Kind: "Part", Share: 1, Name: part, IsHidden: false };
}

/** The sum of the shares of the areas. */
export function TotalShare(areas: readonly Arrangement[]): number {
    return Total(areas.map(area => area.Share));
}

/**
 * The areas of a row or column once the part of the name stands at the place among them, counted from 0. It takes the
 * share of the row or column, but at most half, and the areas keep the proportions of their sizes.
 */
function WithPart(areas: readonly Arrangement[], part: string, place: number, share: number): readonly Arrangement[] {
    const taken = Math.min(share, _mostShare);
    const added: Arrangement = { ...PartAlone(part), Share: taken };
    return areas.map((area): Arrangement => ({ ...area, Share: area.Share * (1 - taken) })).toSpliced(place, 0, added);
}

/**
 * Puts the part of the name at the edge of the whole arrangement, where it takes the share of the width or height, but
 * at most half. In a row, a part at the left or right edge becomes the first or last member of the row, and in a column
 * one at the top or bottom edge.
 */
export function PutAtEdge(arrangement: Arrangement, part: string, edge: Edge, share: number): Arrangement {
    const direction = DirectionOf(edge);
    const areas: readonly Arrangement[] = arrangement.Kind === direction
        ? arrangement.Areas : [{ ...arrangement, Share: 1 }];
    return { Kind: direction, Share: 1, Areas: WithPart(areas, part, IsStart(edge) ? 0 : areas.length, share) };
}

/**
 * Puts the part of the name at the side of its neighbor, another part of the arrangement. It takes the share of the
 * width or height of the whole arrangement, but at most half of the area that it divides with others. It joins the row
 * or column of the neighbor that runs through this side, or else the two divide the area of the neighbor.
 */
export function PutBeside(arrangement: Arrangement, part: string, neighbor: string, side: Edge,
    share: number): Arrangement {
    if (arrangement.Kind === "Part") {
        return arrangement.Name === neighbor
            ? { ...PutAtEdge(arrangement, part, side, share), Share: arrangement.Share } : arrangement;
    }

    const { Areas: areas } = arrangement;
    const runsThroughSide = arrangement.Kind === DirectionOf(side);
    const place = areas.findIndex(area => area.Kind === "Part" && area.Name === neighbor);

    if (runsThroughSide && place !== -1) {
        return { ...arrangement, Areas: WithPart(areas, part, IsStart(side) ? place : place + 1, share) };
    }

    return {
        ...arrangement,
        Areas: areas.map(area => PutBeside(area, part, neighbor, side, runsThroughSide ? share / area.Share : share)),
    };
}

/**
 * The area of the share that the smaller areas fill in the direction, with the proportions of their sizes. One that
 * runs in the same direction gives way to those in it, and a single one fills the area alone.
 */
function Filled(direction: Direction, share: number, areas: readonly Arrangement[]): Arrangement {
    const members = areas.flatMap((area): readonly Arrangement[] => area.Kind === direction
        ? area.Areas.map(inner => ({ ...inner, Share: inner.Share * area.Share })) : [area]);
    const [first] = members;
    const sum = TotalShare(members);
    return first !== undefined && members.length === 1
        ? { ...first, Share: share }
        : { Kind: direction, Share: share, Areas: members.map(member => ({ ...member, Share: member.Share / sum })) };
}

/** The arrangement without the part of the name, or nothing when it is this part. */
function Without(arrangement: Arrangement, part: string): readonly Arrangement[] {
    if (arrangement.Kind === "Part") {
        return arrangement.Name === part ? [] : [arrangement];
    }

    return [Filled(arrangement.Kind, arrangement.Share, arrangement.Areas.flatMap(area => Without(area, part)))];
}

/**
 * Takes the part of the name out of the arrangement. The others take its room and keep the proportions of their sizes.
 * Throws when the arrangement holds no other part.
 */
export function TakeOut(arrangement: Arrangement, part: string): Arrangement {
    const [rest] = Without(arrangement, part);

    if (rest === undefined) {
        throw new Error(`The arrangement holds no part but ${part}.`);
    }

    return rest;
}

/** The names of the parts of the arrangement, from the left to the right and from the top to the bottom. */
export function PartNames(arrangement: Arrangement): readonly string[] {
    return arrangement.Kind === "Part" ? [arrangement.Name] : arrangement.Areas.flatMap(PartNames);
}

/** Whether the arrangement holds the part of the name. */
export function HasPart(arrangement: Arrangement, part: string): boolean {
    return PartNames(arrangement).includes(part);
}

/** Whether every part of the arrangement is hidden. */
export function IsHidden(arrangement: Arrangement): boolean {
    return arrangement.Kind === "Part" ? arrangement.IsHidden : arrangement.Areas.every(IsHidden);
}

/** Those of the areas that have an open part, in their order. */
export function OpenAreas(areas: readonly Arrangement[]): readonly Arrangement[] {
    return areas.filter(area => !IsHidden(area));
}

/**
 * How many strips stand among the areas of a row or a column. Each part of an area whose parts are all hidden has one.
 */
export function StripCount(areas: readonly Arrangement[]): number {
    return areas.filter(IsHidden).flatMap(PartNames).length;
}

/** The arrangement with the change made to the part of the name, and with the others as they are. */
export function ChangePart(arrangement: Arrangement, name: string,
    change: (part: ArrangedPart) => Arrangement): Arrangement {
    if (arrangement.Kind === "Part") {
        return arrangement.Name === name ? change(arrangement) : arrangement;
    }

    return { ...arrangement, Areas: arrangement.Areas.map(area => ChangePart(area, name, change)) };
}

/** Hides the part of the name or opens it again, and leaves the others as they are. */
export function SetHidden(arrangement: Arrangement, part: string, isHidden: boolean): Arrangement {
    return ChangePart(arrangement, part, found => ({ ...found, IsHidden: isHidden }));
}