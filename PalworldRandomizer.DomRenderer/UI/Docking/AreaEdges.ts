import type { Area } from "../Shared/Area.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import { Axes } from "./Direction.ts";
import { DirectionOf, type Edge, Edges, IsStart } from "./Edge.ts";

/** The side of an area at each edge. */
const _sides: Readonly<Record<Edge, "left" | "top" | "right" | "bottom">> = {
    Left: "left", Right: "right", Top: "top", Bottom: "bottom",
};

/** Where the side of the area at the edge lies in the window, in pixels from the left or from the top. */
export function SideOf(area: Area, edge: Edge): number {
    return area[_sides[edge]];
}

/** How far the point lies inside the area from its edge, below 0 for a point outside. */
export function Depth(area: Area, edge: Edge, point: IPoint): number {
    const place = point[Axes[DirectionOf(edge)].Start];
    const side = SideOf(area, edge);
    return IsStart(edge) ? place - side : side - place;
}

/** Whether the point lies in the area, to which its left and its top side belong, but not the other two. */
export function IsIn(area: Area, point: IPoint): boolean {
    return Edges.every(edge => IsStart(edge) ? Depth(area, edge, point) >= 0 : Depth(area, edge, point) > 0);
}