/** The place one step after the place in a list of that many entries, or before it, which goes round the ends. */
export function PlaceAfter(place: number, step: 1 | -1, count: number): number {
    return (place + step + count) % count;
}