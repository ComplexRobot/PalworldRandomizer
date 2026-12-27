import { Axes, type Direction } from "./Direction.ts";

/** An edge of an area. */
export type Edge = "Left" | "Right" | "Top" | "Bottom";

/** The edges of an area in the order in which the menus offer them. */
export const Edges: readonly Edge[] = ["Left", "Right", "Top", "Bottom"];

/** The direction in which an area at the edge and the rest follow each other. */
export function DirectionOf(edge: Edge): Direction {
    return edge === Axes.Row.Start || edge === Axes.Row.End ? "Row" : "Column";
}

/** Whether a row or a column begins at the edge. */
export function IsStart(edge: Edge): boolean {
    return edge === Axes[DirectionOf(edge)].Start;
}