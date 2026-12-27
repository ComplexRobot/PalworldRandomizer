import type { Arrangement } from "./Arrangement.ts";
import { DirectionOf, PartNames, PutAtEdge, PutBeside, TakeOut } from "./ArrangementRules.ts";
import type { Edge } from "./Edge.ts";
import type { IDockPlace } from "./IDockPlace.ts";

/** The edges of an area. */
const _edges: readonly Edge[] = ["Left", "Right", "Top", "Bottom"];

/** The share of the whole width or height that a part gets which brings no width or height of its own. */
const _newShare = 0.25;

/**
 * The share that the part of the name takes of the whole width as a member of a row, or of the whole height as a member
 * of a column. The list is empty when the part is no member of one in the direction.
 */
function LengthIn(arrangement: Arrangement, part: string, direction: "Row" | "Column"): readonly number[] {
    if (arrangement.Kind === "Part") {
        return [];
    }

    const { Kind: kind, Areas: areas } = arrangement;
    return areas.flatMap(area => {
        const lengths = area.Kind === "Part" && area.Part === part && kind === direction
            ? [1] : LengthIn(area, part, direction);
        return kind === direction ? lengths.map(length => length * area.Share) : lengths;
    });
}

/** The order of the parts in their rows and columns as a text, which leaves out their sizes and which are hidden. */
function Order(arrangement: Arrangement): string {
    return arrangement.Kind === "Part"
        ? JSON.stringify(arrangement.Part) : `${arrangement.Kind}(${arrangement.Areas.map(Order).join()})`;
}

/**
 * Moves the part of the name to the place. A part that stood in a row keeps its width in a row, and one that stood in a
 * column its height in a column. Any other gets a quarter of the whole width or height. None takes more than half of
 * the area that it divides there. The others keep the proportions of their sizes. Changes nothing when the part stands
 * at the place already.
 */
export function MovePart(arrangement: Arrangement, part: string, place: IDockPlace): Arrangement {
    const { Neighbor: neighbor, Edge: edge } = place;
    const [share = _newShare] = LengthIn(arrangement, part, DirectionOf(edge));
    const rest = TakeOut(arrangement, part);
    const moved = neighbor === null
        ? PutAtEdge(rest, part, edge, share) : PutBeside(rest, part, neighbor, edge, share);
    return Order(moved) === Order(arrangement) ? arrangement : moved;
}

/**
 * The places to which the part of the name can move, first the edges of the whole and then the sides of each other
 * part. Of places that come to the same, such as the right of one part and the left of the next, it holds the first.
 */
export function PlacesFor(arrangement: Arrangement, part: string): readonly IDockPlace[] {
    const neighbors = [null, ...PartNames(arrangement).filter(name => name !== part)];
    const moves = neighbors.flatMap(neighbor => _edges.map(edge => {
        const place: IDockPlace = { Neighbor: neighbor, Edge: edge };
        return { Place: place, Order: Order(MovePart(arrangement, part, place)) };
    }));
    return moves.filter((move, index) => moves.findIndex(other => other.Order === move.Order) === index)
        .map(move => move.Place);
}