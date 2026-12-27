import { MeasuresOf } from "./AreaMeasures.ts";
import type { Arrangement } from "./Arrangement.ts";
import { PartNames, SetHidden, TakeOut } from "./ArrangementRules.ts";
import type { Direction } from "./Direction.ts";
import { FittedArrangement } from "./FittedArrangement.ts";
import type { IAreaSize } from "./IAreaSize.ts";
import { LeastLength } from "./LeastLength.ts";

/** The arrangement with each of the parts of the names hidden, or with each of them open. */
function SetAllHidden(arrangement: Arrangement, parts: readonly string[], isHidden: boolean): Arrangement {
    return parts.reduce((changed, part) => SetHidden(changed, part, isHidden), arrangement);
}

/** Whether an area of the size is too short in the direction for the open parts of the arrangement. */
function IsTooShort(size: IAreaSize, arrangement: Arrangement, direction: Direction): boolean {
    const measures = MeasuresOf(size, direction);
    return measures.Area < LeastLength(arrangement, direction, measures);
}

/** Whether an area of the size is too small for all parts of the arrangement, once each of them is open. */
export function IsTooSmall(size: IAreaSize, arrangement: Arrangement): boolean {
    const open = SetAllHidden(arrangement, PartNames(arrangement), false);
    return IsTooShort(size, open, "Row") || IsTooShort(size, open, "Column");
}

/**
 * The arrangement as an area of the size shows it before the user opens a panel over the main part: with each of the
 * panels hidden when the area is too small, and with no part below its least size when the area has room for that. An
 * area of an unknown size shows the arrangement as it is.
 */
export function FittedTo(size: IAreaSize | null, arrangement: Arrangement, panels: readonly string[]): Arrangement {
    const isSmall = size !== null && IsTooSmall(size, arrangement);
    return FittedArrangement(isSmall ? SetAllHidden(arrangement, panels, true) : arrangement, size);
}

/** The arrangement with the name of the first part changed to that of the second. */
function Renamed(arrangement: Arrangement, from: string | undefined, to: string): Arrangement {
    if (arrangement.Kind === "Part") {
        return arrangement.Part === from ? { ...arrangement, Part: to } : arrangement;
    }

    return { ...arrangement, Areas: arrangement.Areas.map(area => Renamed(area, from, to)) };
}

/**
 * The arrangement, whose panels are all hidden, with the panel open in the place of the main part, the one that is no
 * panel. The main part is not in it, and neither is a strip for the panel.
 */
function InPlaceOfMain(arrangement: Arrangement, panels: readonly string[], panel: string): Arrangement {
    const main = PartNames(arrangement).find(part => !panels.includes(part));
    return Renamed(TakeOut(arrangement, panel), main, panel);
}

/**
 * The arrangement as an area of the size shows it once the user opens the panel: in the place of the main part when the
 * area is too small, and otherwise at the panel's own place.
 */
export function WithOpenPanel(size: IAreaSize | null, arrangement: Arrangement, panels: readonly string[],
    panel: string): Arrangement {
    return size !== null && IsTooSmall(size, arrangement)
        ? InPlaceOfMain(FittedTo(size, arrangement, panels), panels, panel)
        : FittedTo(size, SetHidden(arrangement, panel, false), panels);
}