import type { Arrangement } from "../Docking/Arrangement.ts";
import { PlaceBesideBorders } from "../Docking/BorderSpace.ts";
import { FittedArrangement } from "../Docking/FittedArrangement.ts";
import type { IAreaSize } from "../Docking/IAreaSize.ts";
import type { IPlace } from "../Docking/IPlace.ts";
import { IsTooSmall } from "../Docking/SmallArea.ts";
import { MiddlePartName, OpenArrangement, ShownPart, WithPageInUseAlone } from "./DockedTabs.ts";
import type { ITabState } from "./ITabState.ts";

/** The tabs as a page area of some size shows them. */
interface IShownTabs {
    /** The state of the tabs as the area shows it. */
    readonly State: ITabState;

    /** The arrangement of the pages that show. */
    readonly Arrangement: Arrangement;

    /** The arrangement with the sizes that the user sees. */
    readonly Fitted: Arrangement;
}

/**
 * The tabs as a page area of the size shows them: with the page in use alone when the area is too small for all pages.
 * The size is null until the browser has laid the area out.
 */
export function ShownTabs(state: ITabState, size: IAreaSize | null): IShownTabs {
    const shown = IsTooSmall(size, OpenArrangement(state)) ? WithPageInUseAlone(state) : state;
    const arrangement = OpenArrangement(shown);
    return { State: shown, Arrangement: arrangement, Fitted: FittedArrangement(arrangement, size) };
}

/** The place in the page area of the page of the tab of the number, which is the middle for a page that is hidden. */
export function PlaceOfPage(shown: IShownTabs, id: number): IPlace {
    return PlaceBesideBorders(shown.Fitted, ShownPart(shown.State, id) ?? MiddlePartName);
}