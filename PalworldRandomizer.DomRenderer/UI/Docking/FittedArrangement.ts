import { MeasuresOf, StripSize } from "./AreaMeasures.ts";
import type { Arrangement } from "./Arrangement.ts";
import { OpenAreas, StripCount, TotalShare } from "./ArrangementRules.ts";
import { Axes } from "./Direction.ts";
import type { IAreaSize } from "./IAreaSize.ts";
import { LeastLength } from "./LeastLength.ts";
import { Total } from "./Lengths.ts";

/** What an open area of a row or a column asks for. */
interface IWish {
    /** The share that the area takes. */
    readonly Share: number;

    /** The least length of the area in rem. */
    readonly Least: number;
}

/**
 * The lengths of areas that divide the length. The areas at the places in the set have their least length, and the
 * others divide the rest by their shares. One that is then too short joins the set.
 */
function Lengths(wishes: readonly IWish[], length: number, atLeast: ReadonlySet<number>): readonly number[] {
    const rest = length - Total(wishes.map((wish, place) => atLeast.has(place) ? wish.Least : 0));
    const shares = Total(wishes.map((wish, place) => atLeast.has(place) ? 0 : wish.Share));
    const lengths = wishes.map((wish, place) => atLeast.has(place) ? wish.Least : rest * wish.Share / shares);
    const tooShort = wishes.flatMap((wish, place) => (lengths[place] ?? 0) < wish.Least ? [place] : []);
    return tooShort.length === 0 ? lengths : Lengths(wishes, length, new Set([...atLeast, ...tooShort]));
}

/**
 * The arrangement as an area of the size shows it: an open part that its share would make smaller than the least size
 * has the least size, and its neighbors give the room. So a smaller window or a larger text makes no part too small,
 * and the arrangement itself stays. A row or a column without room for all its parts keeps their shares, and so does an
 * area of an unknown size.
 */
export function FittedArrangement(area: Arrangement, size: IAreaSize | null): Arrangement {
    if (size === null || area.Kind === "Part") {
        return area;
    }

    const direction = area.Kind;
    const measures = MeasuresOf(size, direction);

    if (LeastLength(area, direction, measures) > measures.Area) {
        return area;
    }

    const open = OpenAreas(area.Areas);
    const length = measures.Area - StripCount(area.Areas) * StripSize;
    const wishes = open.map((inner): IWish =>
        ({ Share: inner.Share, Least: LeastLength(inner, direction, measures) }));
    const fitted = Lengths(wishes, length, new Set());
    const openShare = TotalShare(open);
    return {
        ...area,
        Areas: area.Areas.map(inner => {
            const own = fitted[open.indexOf(inner)];
            return own === undefined ? inner : {
                ...FittedArrangement(inner, { ...size, [Axes[direction].Length]: own }),
                Share: own * openShare / length,
            };
        }),
    };
}