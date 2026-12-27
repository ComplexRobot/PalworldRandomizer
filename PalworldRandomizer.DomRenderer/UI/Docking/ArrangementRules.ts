import type { Arrangement } from "./Arrangement.ts";
import type { Edge } from "./Edge.ts";

/** The most that a part takes of a row or column that it joins, so that the others keep at least half of it. */
const _mostShare = 0.5;

/** The arrangement of the part of the name alone. */
export function PartAlone(part: string): Arrangement {
    return { Kind: "Part", Share: 1, Part: part, IsHidden: false };
}

/** The direction in which an area at the edge and the rest follow each other. */
export function DirectionOf(edge: Edge): "Row" | "Column" {
    return edge === "Left" || edge === "Right" ? "Row" : "Column";
}

/** Whether a row or a column begins at the edge. */
export function IsStart(edge: Edge): boolean {
    return edge === "Left" || edge === "Top";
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
        return arrangement.Part === neighbor
            ? { ...PutAtEdge(arrangement, part, side, share), Share: arrangement.Share } : arrangement;
    }

    const { Areas: areas } = arrangement;
    const runsThroughSide = arrangement.Kind === DirectionOf(side);
    const place = areas.findIndex(area => area.Kind === "Part" && area.Part === neighbor);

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
function Filled(direction: "Row" | "Column", share: number, areas: readonly Arrangement[]): Arrangement {
    const members = areas.flatMap((area): readonly Arrangement[] => area.Kind === direction
        ? area.Areas.map(inner => ({ ...inner, Share: inner.Share * area.Share })) : [area]);
    const [first] = members;
    const sum = members.reduce((total, member) => total + member.Share, 0);
    return first !== undefined && members.length === 1
        ? { ...first, Share: share }
        : { Kind: direction, Share: share, Areas: members.map(member => ({ ...member, Share: member.Share / sum })) };
}

/** The arrangement without the part of the name, or nothing when it is this part. */
function Without(arrangement: Arrangement, part: string): readonly Arrangement[] {
    if (arrangement.Kind === "Part") {
        return arrangement.Part === part ? [] : [arrangement];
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
    return arrangement.Kind === "Part" ? [arrangement.Part] : arrangement.Areas.flatMap(PartNames);
}

/** Whether every part of the arrangement is hidden. */
export function IsHidden(arrangement: Arrangement): boolean {
    return arrangement.Kind === "Part" ? arrangement.IsHidden : arrangement.Areas.every(IsHidden);
}

/** Hides the part of the name or opens it again, and leaves the others as they are. */
export function SetHidden(arrangement: Arrangement, part: string, isHidden: boolean): Arrangement {
    if (arrangement.Kind === "Part") {
        return arrangement.Part === part ? { ...arrangement, IsHidden: isHidden } : arrangement;
    }

    return { ...arrangement, Areas: arrangement.Areas.map(area => SetHidden(area, part, isHidden)) };
}

/**
 * The arrangement without the part of the name, whose neighbors take its room by their shares, or null when it holds no
 * other part.
 */
export function WithoutPart(arrangement: Arrangement, part: string): Arrangement | null {
    if (arrangement.Kind === "Part") {
        return arrangement.Part === part ? null : arrangement;
    }

    const areas = arrangement.Areas.map(area => WithoutPart(area, part)).filter(area => area !== null);
    const [first, second] = areas;

    if (first === undefined) {
        return null;
    }

    if (second === undefined) {
        return { ...first, Share: arrangement.Share };
    }

    const whole = areas.reduce((sum, area) => sum + area.Share, 0);
    return { ...arrangement, Areas: areas.map(area => ({ ...area, Share: area.Share / whole })) };
}