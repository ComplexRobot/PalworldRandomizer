import type { Edge } from "../Docking/Edge.ts";
import type { Area } from "../Shared/Area.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import type { DropSpot } from "./DropSpot.ts";

/** The share of the width or height below the strip that belongs to each edge, so that the middle keeps as much. */
const _edgeShare = 1 / 3;

/** The most pixels from an edge that belong to it, however large the window is. */
const _mostDepth = 96;

/** The share of the depth of the top edge that a pointer from the strip has to pass before it leaves the strip. */
const _slackShare = 1 / 4;

/** The height of the band at the bottom of a window full of tabs that stands for the pages, in pixels. */
const _leastRoom = 24;

/** How many pixels from each of two opposite edges belong to it when they are the length apart. */
function DepthIn(length: number): number {
    return Math.min(Math.max(length, 0) * _edgeShare, _mostDepth);
}

/**
 * The part of the strip over which the pointer reorders the tabs. When the rows of tabs fill the window, a band at its
 * bottom stands for the pages, which scroll into view once the pointer is there. The band belongs to the strip for a
 * tab that the user pressed in it, so that this tab can move beside the others there.
 */
export function ReorderArea(strip: Area, frame: Area, press: IPoint): Area {
    const { left, top, right, bottom } = strip;
    const lowest = frame.bottom - _leastRoom;
    return { left, top, right, bottom: press.Top < lowest ? Math.min(bottom, lowest) : bottom };
}

/**
 * Whether the point counts as one over the strip, which it also does above the strip and beside it. A pointer that was
 * over the strip before stays so a little below it, as a hand does not move along a straight line. The slack is
 * narrower where the strip leaves the pages little room, so that the pointer can still reach the top edge below it.
 */
export function IsOverStrip(point: IPoint, strip: Area, frame: Area, wasOver: boolean): boolean {
    const slack = wasOver ? DepthIn(frame.bottom - strip.bottom) * _slackShare : 0;
    return point.Top < strip.bottom + slack;
}

/**
 * Where a tab goes that the user drops at the point, which is not over the strip, or null outside the window, whose
 * area is the frame. The edges are those of what the window shows below the strip, so that the pointer reaches each of
 * them, also when the window is too low for the whole page area. In a corner, the edge counts whose room the point lies
 * deeper in.
 */
export function DropSpotAt(point: IPoint, strip: Area, frame: Area): DropSpot | null {
    const top = Math.max(strip.bottom, frame.top);
    const isInside = point.Left >= frame.left && point.Left < frame.right && point.Top >= top
        && point.Top < frame.bottom;

    if (!isInside) {
        return null;
    }

    const across = DepthIn(frame.right - frame.left);
    const down = DepthIn(frame.bottom - top);
    const distances: readonly (readonly [Edge, number])[] = [
        ["Left", (point.Left - frame.left) / across],
        ["Right", (frame.right - point.Left) / across],
        ["Top", (point.Top - top) / down],
        ["Bottom", (frame.bottom - point.Top) / down],
    ];
    const [edge, distance] = distances.reduce((nearest, other) => other[1] < nearest[1] ? other : nearest);
    return distance < 1 ? edge : "Middle";
}