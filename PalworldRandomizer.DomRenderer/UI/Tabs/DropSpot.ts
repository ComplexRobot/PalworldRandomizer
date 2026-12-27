import type { Edge } from "../Docking/Edge.ts";

/** Where a tab goes that the user drops on the pages: an edge of the window, at which it docks, or the middle. */
export type DropSpot = Edge | "Middle";