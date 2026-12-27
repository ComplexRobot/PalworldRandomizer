import type { Arrangement } from "./Arrangement.ts";
import { PartNames, PutAtEdge, PutBeside, TakeOut } from "./ArrangementRules.ts";
import type { Direction } from "./Direction.ts";
import { DirectionOf, Edges } from "./Edge.ts";
import type { IDockPlace } from "./IDockPlace.ts";

/** The share of the whole width or height that a part gets which brings no width or height of its own. */
const _newShare = 0.25;

/**
 * The share that the part of the name takes of the whole width as a member of a row, or of the whole height as a member
 * of a column. The list is empty when the part is no member of one in the direction.
 */
function SharesOfWhole(arrangement: Arrangement, part: string, direction: Direction): readonly number[] {
    if (arrangement.Kind === "Part") {
        return [];
    }

    const { Kind: kind, Areas: areas } = arrangement;
    return areas.flatMap(area => {
        const shares = area.Kind === "Part" && area.Name === part && kind === direction
            ? [1] : SharesOfWhole(area, part, direction);
        return kind === direction ? shares.map(share => share * area.Share) : shares;
    });
}

/** The order of the parts in their rows and columns as a text, which leaves out their sizes and which are hidden. */
function Order(arrangement: Arrangement): string {
    return arrangement.Kind === "Part"
        ? JSON.stringify(arrangement.Name) : `${arrangement.Kind}(${arrangement.Areas.map(Order).join()})`;
}

/**
 * Moves the part of the name to the place. A part that stood in a row keeps its width in a row, and one that stood in a
 * column its height in a column. Any other gets a quarter of the whole width or height. None takes more than half of
 * the area that it divides there. The others keep the proportions of their sizes. The part is open at its new
 * place. Changes nothing when it stands at the place already.
 */
export function MovePart(arrangement: Arrangement, part: string, place: IDockPlace): Arrangement {
    const { Neighbor: neighbor, Edge: edge } = place;
    const [share = _newShare] = SharesOfWhole(arrangement, part, DirectionOf(edge));
    const rest = TakeOut(arrangement, part);
    const moved = neighbor === null
        ? PutAtEdge(rest, part, edge, share) : PutBeside(rest, part, neighbor, edge, share);
    return Order(moved) === Order(arrangement) ? arrangement : moved;
}

/**
 * The places without those at which the part of the name comes to stand as at an earlier one, such as the left of a
 * part after the right of the part before it.
 */
export function DistinctPlaces(arrangement: Arrangement, part: string,
    places: readonly IDockPlace[]): readonly IDockPlace[] {
    /** The order of the parts once the part of the name stands at the place. */
    function OrderAt(place: IDockPlace): string {
        return Order(MovePart(arrangement, part, place));
    }

    const orders = places.map(OrderAt);
    return places.filter((place, index) => orders.indexOf(OrderAt(place)) === index);
}

/**
 * The places to which the part of the name can move, each once: first the edges of the whole and then the sides of
 * each other part.
 */
export function PlacesFor(arrangement: Arrangement, part: string): readonly IDockPlace[] {
    const neighbors = [null, ...PartNames(arrangement).filter(name => name !== part)];
    return DistinctPlaces(arrangement, part, neighbors.flatMap(neighbor =>
        Edges.map((edge): IDockPlace => ({ Neighbor: neighbor, Edge: edge }))));
}