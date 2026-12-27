import type { IAreaSize } from "../Docking/IAreaSize.ts";
import type { IPlace } from "../Docking/IPlace.ts";
import { DropTab } from "./DockRules.ts";
import type { IDropTarget } from "./IDropTarget.ts";
import type { ITabState } from "./ITabState.ts";
import { PlaceOfPage, ShownTabs } from "./ShownTabs.ts";

/**
 * The place in the page area of the size that the page of the dragged tab has after a release of the pointer: a part of
 * its own at an edge, or else the middle, also for a tab that closed during the drag. An area that is then too small
 * for all pages shows this page alone, so the place is the whole area. Beside others, the page has at least the least
 * size of a part and ends before a border.
 */
export function DropPlace(state: ITabState, target: IDropTarget, size: IAreaSize | null): IPlace {
    return PlaceOfPage(ShownTabs(DropTab(state, target), size), target.TabId);
}