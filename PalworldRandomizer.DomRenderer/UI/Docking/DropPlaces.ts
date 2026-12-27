import type { IPoint } from "../Shared/IPoint.ts";
import type { Arrangement } from "./Arrangement.ts";
import { DirectionOf, IsStart } from "./ArrangementRules.ts";
import type { Edge } from "./Edge.ts";
import type { IDockPlace } from "./IDockPlace.ts";
import { DistinctPlaces } from "./MoveRules.ts";

/** The sides and the size of an area in the window, in pixels. */
type Area = Readonly<Pick<DOMRect, "left" | "top" | "right" | "bottom" | "width" | "height">>;

/** Where a part or its strip lies in the window. */
interface IPartArea {
    /** The name of the part. */
    readonly Name: string;

    /** The area that the part or its strip takes. */
    readonly Area: Area;
}

/** The side of an area at each edge. */
const _sides: Readonly<Record<Edge, "left" | "top" | "right" | "bottom">> = {
    Left: "left", Right: "right", Top: "top", Bottom: "bottom",
};

/** The edges of an upright area in the order in which a narrow one offers them from its top to its bottom. */
const _edgesDown: readonly [Edge, Edge, Edge, Edge] = ["Top", "Left", "Right", "Bottom"];

/** The edges of a low area in the order in which a narrow one offers them from its left to its right. */
const _edgesAcross: readonly [Edge, Edge, Edge, Edge] = ["Left", "Top", "Bottom", "Right"];

/** The least width and height, in pixels, of what a finger hits, by success criterion 2.5.8 of WCAG 2.2. */
const _leastTarget = 24;

/** The share of the longer side of a part that stands for each of its two ends. */
const _endShare = 0.25;

/** How far the point lies inside the area from its edge, below 0 for a point outside. */
function Depth(area: Area, edge: Edge, point: IPoint): number {
    const place = DirectionOf(edge) === "Row" ? point.Left : point.Top;
    const side = area[_sides[edge]];
    return IsStart(edge) ? place - side : side - place;
}

/** Whether the point lies in the area. */
function IsIn(area: Area, point: IPoint): boolean {
    return _edgesDown.every(edge => IsStart(edge) ? Depth(area, edge, point) >= 0 : Depth(area, edge, point) > 0);
}

/** Whether the point in the area lies in the band along its edge that stands for this edge. */
function IsInBand(area: Area, edge: Edge, point: IPoint): boolean {
    const depth = Depth(area, edge, point);
    return IsStart(edge) ? depth < _leastTarget : depth <= _leastTarget;
}

/** How far the point lies from the area, across or down, or 0 for a point in it. */
function Distance(area: Area, point: IPoint): number {
    return Math.max(0, ..._edgesDown.map(edge => -Depth(area, edge, point)));
}

/** The edges of the whole area that the part in it touches, give or take a fraction of a pixel. */
function TouchedEdges(whole: Area, part: Area): readonly Edge[] {
    return _edgesDown.filter(edge => Math.abs(whole[_sides[edge]] - part[_sides[edge]]) < 1);
}

/** The width of the band along the edge of the part that stands for the edge of the whole area. */
function Band(touched: readonly Edge[], edge: Edge): number {
    return touched.includes(edge) ? _leastTarget : 0;
}

/** The width or height of the part between the bands at the two edges. */
function Room(part: Area, touched: readonly Edge[], start: Edge, end: Edge): number {
    return (DirectionOf(start) === "Row" ? part.width : part.height) - Band(touched, start) - Band(touched, end);
}

/** How far the point is on the way from the one edge of the part to the other, between their bands, from 0 to 1. */
function Way(point: IPoint, part: Area, touched: readonly Edge[], start: Edge, end: Edge): number {
    return (Depth(part, start, point) - Band(touched, start)) / Room(part, touched, start, end);
}

/** Whether two places beside each other have too little room for a finger in the width or the height of the part. */
function IsNarrow(part: Area, touched: readonly Edge[]): boolean {
    return Math.min(Room(part, touched, "Left", "Right"), Room(part, touched, "Top", "Bottom")) < 2 * _leastTarget;
}

/** The side of the part that the point stands for: one of its ends, or in the middle the nearer of the other two. */
function SideAt(point: IPoint, part: Area, touched: readonly Edge[]): Edge {
    const [start, first, second, end] = part.height > part.width ? _edgesDown : _edgesAcross;
    const way = Way(point, part, touched, start, end);

    if (way < _endShare) {
        return start;
    }

    if (way >= 1 - _endShare) {
        return end;
    }

    return Way(point, part, touched, first, second) < 0.5 ? first : second;
}

/**
 * The places that a narrow part offers one after the other along its length: its four sides and the edges of the whole
 * area that it touches, each place of the moved part once.
 */
function PlacesAlong(part: IPartArea, touched: readonly Edge[], arrangement: Arrangement,
    moved: string): readonly IDockPlace[] {
    const edges = part.Area.height > part.Area.width ? _edgesDown : _edgesAcross;
    return DistinctPlaces(arrangement, moved, edges.flatMap((edge): readonly IDockPlace[] => {
        const side: IDockPlace = { Neighbor: part.Name, Edge: edge };
        const places: readonly IDockPlace[] = touched.includes(edge) ? [{ Neighbor: null, Edge: edge }, side] : [side];
        return IsStart(edge) ? places : places.toReversed();
    }));
}

/** The place at the point on a narrow part, whose places have the same length. */
function PlaceAlong(point: IPoint, part: Area, places: readonly IDockPlace[]): IDockPlace | null {
    const way = part.height > part.width
        ? Depth(part, "Top", point) / part.height : Depth(part, "Left", point) / part.width;
    const index = Math.floor(way * places.length);
    return places[Math.min(Math.max(index, 0), places.length - 1)] ?? null;
}

/**
 * The place to which the moved part goes when the pointer lets go of it at the point, or null when it stays where it
 * is. The parts of the arrangement lie in the whole area. A band along each edge of the whole area stands for that
 * edge. The rest of a part, or of the nearest one for a point between two, stands for its sides: the outer quarters of
 * its longer side for its two ends, and the middle for the other two. A part too narrow for this offers its places one
 * after the other along its length, and also those of the edges that it touches. The moved part itself stands for no
 * place beyond the bands.
 */
export function PlaceAt(point: IPoint, whole: Area, parts: readonly IPartArea[], arrangement: Arrangement,
    moved: string): IDockPlace | null {
    const [part] = parts.toSorted((first, second) => Distance(first.Area, point) - Distance(second.Area, point));

    if (part === undefined || !IsIn(whole, point)) {
        return null;
    }

    const touched = TouchedEdges(whole, part.Area);

    if (part.Name !== moved && IsNarrow(part.Area, touched)) {
        return PlaceAlong(point, part.Area, PlacesAlong(part, touched, arrangement, moved));
    }

    const [edge] = _edgesDown.filter(near => IsInBand(whole, near, point))
        .toSorted((first, second) => Depth(whole, first, point) - Depth(whole, second, point));

    if (edge !== undefined) {
        return { Neighbor: null, Edge: edge };
    }

    return part.Name === moved ? null : { Neighbor: part.Name, Edge: SideAt(point, part.Area, touched) };
}