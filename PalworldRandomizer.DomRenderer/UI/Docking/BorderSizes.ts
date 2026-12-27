import { StripSize } from "./AreaMeasures.ts";
import { AreaPlace } from "./AreaPlace.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import type { IAreaMeasures } from "./IAreaMeasures.ts";
import type { IBorder } from "./IBorder.ts";
import { LeastLength } from "./LeastLength.ts";

/** The size of a neighbor of a border. */
interface INeighborSize {
    /** The share that the neighbor takes of the row or the column. */
    readonly Share: number;

    /** The length of the neighbor in rem. */
    readonly Length: number;

    /** The least length that the border can give the neighbor, in rem. */
    readonly LeastLength: number;
}

/** The size of the neighbor before a border and that of the one after it. */
type NeighborSizes = readonly [INeighborSize, INeighborSize];

/** The least distance in rem that counts as a move, so that a rounded length is none. */
const _leastMove = 0.001;

/** The areas of the row or the column in which the border stands, or none when the arrangement does not hold it. */
function AreasAround(arrangement: Arrangement, border: IBorder): readonly Arrangement[] {
    return border.Path.reduce<readonly Arrangement[]>((inner, place) => {
        const next = inner[place];
        return next === undefined || next.Kind === "Part" ? [] : next.Areas;
    }, arrangement.Kind === "Part" ? [] : arrangement.Areas);
}

/** The areas before and after the border. Throws when the arrangement does not hold them. */
function NeighborsOf(arrangement: Arrangement, border: IBorder): readonly [Arrangement, Arrangement] {
    const areas = AreasAround(arrangement, border);
    const [before, after] = [areas[border.Before], areas[border.After]];

    if (before === undefined || after === undefined) {
        throw new Error("The arrangement does not hold the neighbors of the border.");
    }

    return [before, after];
}

/**
 * The sizes of the neighbors of the border. A neighbor that is smaller than its parts need, as in a window without
 * room for all parts, can grow, and gets no smaller.
 */
function SizesOf(arrangement: Arrangement, border: IBorder, measures: IAreaMeasures): NeighborSizes {
    /** The size of the neighbor. */
    function SizeOf(area: Arrangement): INeighborSize {
        const place = AreaPlace(arrangement, area);
        const { Share: share, Strips: strips } = border.Direction === "Row" ? place.Width : place.Height;
        const length = share * measures.Area + strips * StripSize;
        const least = LeastLength(area, border.Direction, measures);
        return { Share: area.Share, Length: length, LeastLength: Math.min(least, length) };
    }

    const [before, after] = NeighborsOf(arrangement, border);
    return [SizeOf(before), SizeOf(after)];
}

/** The area with the share, or the area itself when it has this share already. */
function WithShare(area: Arrangement, share = area.Share): Arrangement {
    return share === area.Share ? area : { ...area, Share: share };
}

/**
 * The change that gives the areas of the row or the column to which the path leads the shares, in their order. It
 * returns the given arrangement itself when they have these shares already.
 */
function ShareChange(path: readonly number[], shares: readonly number[]): ArrangementChange {
    const [next, ...rest] = path;
    return arrangement => {
        if (arrangement.Kind === "Part") {
            return arrangement;
        }

        const areas = arrangement.Areas.map((area, place) => {
            if (next === undefined) {
                return WithShare(area, shares[place]);
            }

            return next === place ? ShareChange(rest, shares)(area) : area;
        });
        return areas.every((area, place) => area === arrangement.Areas[place])
            ? arrangement : { ...arrangement, Areas: areas };
    };
}

/** The change that gives the row or the column of the border the shares that it has in the arrangement. */
export function BorderReturn(arrangement: Arrangement, border: IBorder): ArrangementChange {
    return ShareChange(border.Path, AreasAround(arrangement, border).map(area => area.Share));
}

/**
 * The change that moves the border by the distance in rem, to the right or down, or left or up when it is below 0, from
 * where the shown arrangement has it. The border goes no further than the least lengths allow, and the other areas of
 * its row or column keep the sizes that they show. A border that cannot move leaves the arrangement as it is, because
 * the shown sizes may only fit a window that is small for now.
 */
export function BorderMove(arrangement: Arrangement, shown: Arrangement, border: IBorder, measures: IAreaMeasures,
    distance: number): ArrangementChange {
    const [before, after] = SizesOf(shown, border, measures);
    const both = before.Length + after.Length;
    const length = Math.min(Math.max(before.Length + distance, before.LeastLength), both - after.LeastLength);

    if (Math.abs(length - before.Length) < _leastMove) {
        return BorderReturn(arrangement, border);
    }

    const share = (before.Share + after.Share) * length / both;
    const shares = AreasAround(shown, border).map(area => area.Share);
    return ShareChange(border.Path,
        shares.with(border.Before, share).with(border.After, before.Share + after.Share - share));
}

/** The part of the length of both neighbors that the one before the border takes, in whole percent. */
export function BorderPosition(arrangement: Arrangement, border: IBorder): number {
    const [before, after] = NeighborsOf(arrangement, border);
    return Math.round(100 * before.Share / (before.Share + after.Share));
}