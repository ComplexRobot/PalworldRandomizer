import type { Arrangement } from "../Docking/Arrangement.ts";
import { HasPart, PartAlone, TakeOut } from "../Docking/ArrangementRules.ts";
import { Axes } from "../Docking/Direction.ts";
import type { Edge } from "../Docking/Edge.ts";
import type { IPage } from "../Pages/IPage.ts";
import { IsOpen } from "./IsOpen.ts";
import type { ITabState } from "./ITabState.ts";

/** The name of the part of the arrangement of the tabs that stands for the middle. */
export const MiddlePartName = "Middle";

/** The arrangement of the tabs while none is docked. */
export function MiddleAlone(): Arrangement {
    return PartAlone(MiddlePartName);
}

/** The name of the part of the arrangement that a docked tab of the number has. */
export function TabPartName(id: number): string {
    return `Tab ${String(id)}`;
}

/** Whether the tab of the number is docked, or was when it closed. */
export function IsDocked(state: ITabState, id: number): boolean {
    return HasPart(state.Arrangement, TabPartName(id));
}

/** The arrangement without the tab of the number, or the same one when the tab is not docked. */
export function WithoutTab(arrangement: Arrangement, id: number): Arrangement {
    const name = TabPartName(id);
    return HasPart(arrangement, name) ? TakeOut(arrangement, name) : arrangement;
}

/** The arrangement of the middle and of the docked tabs that are open, as the page area shows it. */
export function OpenArrangement(state: ITabState): Arrangement {
    return state.ClosedIds.reduce(WithoutTab, state.Arrangement);
}

/**
 * The state as an area that is too small for all pages shows it: with no docked tab, so that the middle shows the page
 * of the selected tab, the one last in use.
 */
export function WithPageInUseAlone(state: ITabState): ITabState {
    return { ...state, Arrangement: MiddleAlone() };
}

/** The place among the areas of the one that holds the part of the name, or -1 when none does. */
function PlaceOf(areas: readonly Arrangement[], name: string): number {
    return areas.findIndex(area => HasPart(area, name));
}

/** The side of the middle on which the part of the name stands, or null for a part that the arrangement lacks. */
function SideOf(arrangement: Arrangement, name: string): Edge | null {
    if (arrangement.Kind === "Part") {
        return null;
    }

    const place = PlaceOf(arrangement.Areas, name);
    const middlePlace = PlaceOf(arrangement.Areas, MiddlePartName);
    const area = arrangement.Areas[place];

    if (area === undefined) {
        return null;
    }

    if (place === middlePlace) {
        return SideOf(area, name);
    }

    const { Start: start, End: end } = Axes[arrangement.Kind];
    return place < middlePlace ? start : end;
}

/** The edge of the window at which the tab of the number is docked, or null while it is not. */
export function DockedEdge(state: ITabState, id: number): Edge | null {
    return SideOf(state.Arrangement, TabPartName(id));
}

/** The number of the open tab whose page the middle shows: of those that are not docked, the one last in use. */
export function MiddleTabId(state: ITabState): number | undefined {
    return state.UsedIds.findLast(id => IsOpen(state, id) && !IsDocked(state, id));
}

/** The name of the part of the arrangement that the page of the tab fills, or null while the page does not show. */
export function ShownPart(state: ITabState, id: number): string | null {
    if (!IsOpen(state, id)) {
        return null;
    }

    if (IsDocked(state, id)) {
        return TabPartName(id);
    }

    return id === MiddleTabId(state) ? MiddlePartName : null;
}

/** The pages that show: that in the middle and those of the docked tabs. */
export function ShownPages(state: ITabState): readonly IPage[] {
    return state.Tabs.filter(tab => ShownPart(state, tab.Id) !== null).map(tab => tab.Page);
}