import type { Edge } from "./Edge.ts";

/** A place that a part can take in an arrangement: an edge of the whole or a side of another part. */
export interface IDockPlace {
    /** The name of the part at whose side the place is, or null for an edge of the whole arrangement. */
    readonly Neighbor: string | null;

    /** The edge of the whole arrangement, or the side of the neighbor. */
    readonly Edge: Edge;
}