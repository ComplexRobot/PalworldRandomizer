import { AreaPlace } from "./AreaPlace.ts";
import type { Arrangement } from "./Arrangement.ts";
import { PartNames, TakeOut } from "./ArrangementRules.ts";
import { Axes, type Direction } from "./Direction.ts";
import { Total } from "./Lengths.ts";

/**
 * The share of the whole width that the area has in the arrangement of the open parts as a member of a row, or of the
 * whole height as one of a column. It is 0 when none of the parts of the area is open.
 */
function OpenShareOfWhole(area: Arrangement, direction: Direction, open: Arrangement): number {
    const names = PartNames(area);
    const openNames = PartNames(open);
    const closed = names.filter(name => !openNames.includes(name));

    if (closed.length === names.length) {
        return 0;
    }

    return AreaPlace(open, closed.reduce(TakeOut, area))[Axes[direction].Length].Share;
}

/**
 * The arrangement with the sizes that its open parts have in the second arrangement, which is the first one without its
 * closed parts and holds no hidden part. In each row and column, the areas without an open part keep their shares, and
 * the others divide the rest. So a closed part that opens again has the size that it had.
 */
export function WithOpenSizes(arrangement: Arrangement, open: Arrangement): Arrangement {
    if (arrangement.Kind === "Part") {
        return arrangement;
    }

    const { Kind: direction, Areas: areas } = arrangement;
    const sharesOfWhole = areas.map(area => OpenShareOfWhole(area, direction, open));
    const openShareOfWhole = Total(sharesOfWhole);
    const openShare = Total(areas.map((area, place) => sharesOfWhole[place] === 0 ? 0 : area.Share));
    return {
        ...arrangement,
        Areas: areas.map((area, place) => {
            const shareOfWhole = sharesOfWhole[place] ?? 0;
            return shareOfWhole === 0
                ? area : { ...WithOpenSizes(area, open), Share: openShare * shareOfWhole / openShareOfWhole };
        }),
    };
}