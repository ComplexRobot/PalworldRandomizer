import { PartNames } from "../Docking/ArrangementRules.ts";
import type { IAreaSize } from "../Docking/IAreaSize.ts";
import type { IPlace } from "../Docking/IPlace.ts";
import { PartPlace } from "../Docking/PartPlaces.ts";
import { MiddlePartName, OpenArrangement, TabPartName } from "./DockedTabs.ts";
import { DockTab, UndockTab } from "./DockRules.ts";
import type { IDropTarget } from "./IDropTarget.ts";
import type { ITabState } from "./ITabState.ts";
import { AsShown } from "./ShownTabs.ts";

/**
 * The place in the page area of the size that the page of the dragged tab has after a release of the pointer: a part of
 * its own at an edge, or else the middle, also for a tab that closed during the drag. An area that is then too small
 * for all pages shows this page alone, so the place is the whole area.
 */
export function DropPlace(state: ITabState, target: IDropTarget, size: IAreaSize | null): IPlace {
    const { TabId: id, Spot: spot } = target;
    const dropped = spot === "Middle" ? UndockTab(state, id) : DockTab(state, id, spot);
    const arrangement = OpenArrangement(AsShown(dropped, size));
    const name = TabPartName(id);
    return PartPlace(arrangement, PartNames(arrangement).includes(name) ? name : MiddlePartName).Place;
}