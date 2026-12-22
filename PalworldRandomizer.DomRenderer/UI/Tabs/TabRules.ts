import type { ITab } from "./ITab.ts";
import type { ITabState } from "./ITabState.ts";

/** A new selected tab at the place among the tabs. */
function WithNewTabAt(state: ITabState, place: number): ITabState {
    const tab: ITab = { Id: state.NextId, SearchText: "" };
    return { ...state, Tabs: state.Tabs.toSpliced(place, 0, tab), SelectedId: tab.Id, NextId: tab.Id + 1 };
}

/** The tabs that are open, in the order of the strip. */
function OpenTabs(state: ITabState): readonly ITab[] {
    return state.Tabs.filter(tab => !state.ClosedIds.includes(tab.Id));
}

/** Selects the tab, or changes nothing when there is none. */
function Select(state: ITabState, tab: ITab | undefined): ITabState {
    return tab === undefined ? state : { ...state, SelectedId: tab.Id };
}

/** Selects the open tab that many places after the selected one, and goes on at the other end. */
function SelectAfter(state: ITabState, places: number): ITabState {
    const tabs = OpenTabs(state);
    const place = tabs.findIndex(tab => tab.Id === state.SelectedId);
    return Select(state, tabs.at((place + places) % tabs.length));
}

/** The tabs of a new window: one tab. */
export function FirstTab(): ITabState {
    return WithNewTabAt({ Tabs: [], ClosedIds: [], SelectedId: 0, NextId: 1 }, 0);
}

/** Adds a tab after the others and selects it. */
export function AddTab(state: ITabState): ITabState {
    return WithNewTabAt(state, state.Tabs.length);
}

/** Selects the open tab of the number. */
export function SelectTab(state: ITabState, id: number): ITabState {
    return Select(state, OpenTabs(state).find(tab => tab.Id === id));
}

/** Selects the open tab at the place, counted from 0, or changes nothing when there are fewer. */
export function SelectTabAt(state: ITabState, place: number): ITabState {
    return Select(state, OpenTabs(state)[place]);
}

/** Selects the open tab after the selected one, and after the last one the first. */
export function SelectNextTab(state: ITabState): ITabState {
    return SelectAfter(state, 1);
}

/** Selects the open tab before the selected one, and before the first one the last. */
export function SelectPreviousTab(state: ITabState): ITabState {
    return SelectAfter(state, -1);
}

/**
 * Closes the open tab of the number, which can still come back to its place. When it was the selected one, selects the
 * next open tab after it, else the last one before it, else a new tab right after it.
 */
export function CloseTab(state: ITabState, id: number): ITabState {
    const place = state.Tabs.findIndex(tab => tab.Id === id);

    if (place < 0 || state.ClosedIds.includes(id)) {
        return state;
    }

    const closed: ITabState = { ...state, ClosedIds: [...state.ClosedIds, id] };

    if (id !== state.SelectedId) {
        return closed;
    }

    const open = OpenTabs(closed);
    const next = open.find(tab => state.Tabs.indexOf(tab) > place) ?? open.at(-1);
    return next === undefined ? WithNewTabAt(closed, place + 1) : Select(closed, next);
}

/** Brings back the closed tab of the number to its place and selects it. */
export function RestoreTab(state: ITabState, id: number): ITabState {
    return state.ClosedIds.includes(id)
        ? { ...state, ClosedIds: state.ClosedIds.filter(closedId => closedId !== id), SelectedId: id } : state;
}

/** Forgets the closed tab of the number, which cannot come back any more. */
export function ForgetTab(state: ITabState, id: number): ITabState {
    return state.ClosedIds.includes(id) ? {
        ...state,
        Tabs: state.Tabs.filter(tab => tab.Id !== id),
        ClosedIds: state.ClosedIds.filter(closedId => closedId !== id),
    } : state;
}

/** Puts the text into the search box of the tab of the number. */
export function SearchIn(state: ITabState, id: number, text: string): ITabState {
    return { ...state, Tabs: state.Tabs.map(tab => tab.Id === id ? { ...tab, SearchText: text } : tab) };
}