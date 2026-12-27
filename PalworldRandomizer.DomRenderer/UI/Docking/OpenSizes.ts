import { AreaPlace } from "./AreaPlace.ts";
import type { Arrangement } from "./Arrangement.ts";
import { PartNames, TakeOut } from "./ArrangementRules.ts";

/**
 * The share of the whole width that the area has in the arrangement of the open parts as a member of a row, or of the
 * whole height as one of a column. It is 0 when none of the parts of the area is open.
 */
function OpenLength(area: Arrangement, direction: "Row" | "Column", open: Arrangement): number {
    const names = PartNames(area);
    const openNames = PartNames(open);
    const closed = names.filter(name => !openNames.includes(name));

    if (closed.length === names.length) {
        return 0;
    }

    const { Width: width, Height: height } = AreaPlace(open, closed.reduce(TakeOut, area));
    return direction === "Row" ? width.Share : height.Share;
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
    const lengths = areas.map(area => OpenLength(area, direction, open));
    const openLength = lengths.reduce((sum, length) => sum + length, 0);
    const openShare = areas.reduce((sum, area, place) => lengths[place] === 0 ? sum : sum + area.Share, 0);
    return {
        ...arrangement,
        Areas: areas.map((area, place) => {
            const length = lengths[place] ?? 0;
            return length === 0 ? area : { ...WithOpenSizes(area, open), Share: openShare * length / openLength };
        }),
    };
}