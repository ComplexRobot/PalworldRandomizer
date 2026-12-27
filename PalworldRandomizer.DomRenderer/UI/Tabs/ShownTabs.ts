import type { IAreaSize } from "../Docking/IAreaSize.ts";
import { IsTooSmall } from "../Docking/SmallArea.ts";
import { OpenArrangement, WithPageInUseAlone } from "./DockedTabs.ts";
import type { ITabState } from "./ITabState.ts";

/**
 * The state as a page area of the size shows it: with the page in use alone when the area is too small for all pages.
 * The size is null until the browser has laid the area out.
 */
export function AsShown(state: ITabState, size: IAreaSize | null): ITabState {
    return size !== null && IsTooSmall(size, OpenArrangement(state)) ? WithPageInUseAlone(state) : state;
}