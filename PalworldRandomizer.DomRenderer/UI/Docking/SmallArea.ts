import type { Arrangement } from "./Arrangement.ts";
import { PartNames, SetHidden, TakeOut } from "./ArrangementRules.ts";
import type { IAreaSize } from "./IAreaSize.ts";

/** The least size at which a part is of use beside others. */
const _leastPart: IAreaSize = { Width: 20, Height: 10 };

/** The sum of the numbers. */
function Sum(numbers: readonly number[]): number {
    return numbers.reduce((sum, number) => sum + number, 0);
}

/** The least size at which the arrangement holds all its parts, each open, whatever their shares are. */
function LeastSize(arrangement: Arrangement): IAreaSize {
    if (arrangement.Kind === "Part") {
        return _leastPart;
    }

    const sizes = arrangement.Areas.map(LeastSize);
    const widths = sizes.map(size => size.Width);
    const heights = sizes.map(size => size.Height);
    return arrangement.Kind === "Row"
        ? { Width: Sum(widths), Height: Math.max(...heights) }
        : { Width: Math.max(...widths), Height: Sum(heights) };
}

/** Whether an area of the size is too small for all parts of the arrangement. */
export function IsTooSmall(size: IAreaSize, arrangement: Arrangement): boolean {
    const least = LeastSize(arrangement);
    return size.Width < least.Width || size.Height < least.Height;
}

/** The arrangement with each of the panels hidden, as an area that is too small shows it. */
export function WithHiddenPanels(arrangement: Arrangement, panels: readonly string[]): Arrangement {
    return panels.reduce((changed, panel) => SetHidden(changed, panel, true), arrangement);
}

/**
 * The arrangement as an area of the size shows it before the user opens a panel over the main part: with each of the
 * panels hidden when the area is too small, and else as it is. An area of an unknown size is never too small.
 */
export function FittedTo(size: IAreaSize | null, arrangement: Arrangement, panels: readonly string[]): Arrangement {
    return size !== null && IsTooSmall(size, arrangement) ? WithHiddenPanels(arrangement, panels) : arrangement;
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
export function InPlaceOfMain(arrangement: Arrangement, panels: readonly string[], panel: string): Arrangement {
    const main = PartNames(arrangement).find(part => !panels.includes(part));
    return Renamed(TakeOut(arrangement, panel), main, panel);
}