import type { ArrangementChange } from "../Docking/ArrangementChange.ts";
import type { HistoryChange } from "../History/HistoryChange.ts";
import { NewHistory } from "../History/HistoryRules.ts";
import type { IPage } from "../Pages/IPage.ts";
import { FirstArrangement } from "../Pages/PageArrangement.ts";
import type { PageName } from "../Pages/PageName.ts";
import { FirstEntry } from "../Settings/CategoryRules.ts";
import { PlaceAfter } from "../Shared/PlaceAfter.ts";
import { IsDocked, MiddleAlone, MiddleTabId, WithoutTab } from "./DockedTabs.ts";
import type { ITab } from "./ITab.ts";
import type { ITabState } from "./ITabState.ts";
import type { TabChange } from "./TabChange.ts";

/** The page of the name as it opens, in the arrangement that the user last gave it, if any. */
function NewPage(state: ITabState, name: PageName): IPage {
    return {
        Name: name,
        History: NewHistory(FirstEntry(name)),
        Arrangement: state.LastArrangements[name] ?? FirstArrangement(name),
    };
}

/** Selects the tab of the number, whose page comes into view. */
function WithSelected(state: ITabState, id: number): ITabState {
    const others = state.UsedIds.filter(other => other !== id);
    return { ...state, SelectedId: id, UsedIds: [...others, id], PageCalls: state.PageCalls + 1 };
}

/** A new tab at the place among the tabs, which counts as the one in use before the selected one. */
function WithNewTabAt(state: ITabState, place: number): ITabState {
    const tab: ITab = { Id: state.NextId, Page: NewPage(state, "NewTab"), SearchText: "" };
    return {
        ...state,
        Tabs: state.Tabs.toSpliced(place, 0, tab),
        UsedIds: state.UsedIds.toSpliced(-1, 0, tab.Id),
        NextId: tab.Id + 1,
    };
}

/** A new selected tab at the place among the tabs. */
function WithSelectedNewTabAt(state: ITabState, place: number): ITabState {
    return WithSelected(WithNewTabAt(state, place), state.NextId);
}

/** The state with a tab for the middle: a new one at the place among the tabs when every open tab is docked. */
export function WithMiddleTab(state: ITabState, place: number): ITabState {
    return MiddleTabId(state) === undefined ? WithNewTabAt(state, place) : state;
}

/** The tabs that are open, in the order of the strip. */
export function OpenTabs(state: ITabState): readonly ITab[] {
    return state.Tabs.filter(tab => !state.ClosedIds.includes(tab.Id));
}

/** The tabs in the order in which they came, which stays the same while the user moves them in the strip. */
export function TabsByAge(state: ITabState): readonly ITab[] {
    return state.Tabs.toSorted((first, second) => first.Id - second.Id);
}

/**
 * Of the candidates, by default the open tabs, the one near the place among the tabs, counted from 0: the first one
 * from the place on, else the last one before it. Undefined without a candidate.
 */
export function TabNear(state: ITabState, place: number, candidates = OpenTabs(state)): ITab | undefined {
    return candidates.find(tab => state.Tabs.indexOf(tab) >= place) ?? candidates.at(-1);
}

/** Selects the tab, or changes nothing for a missing one. */
function Select(state: ITabState, tab: ITab | undefined): ITabState {
    return tab === undefined ? state : WithSelected(state, tab.Id);
}

/** Selects the open tab one step after the selected one, or before it, and goes on at the other end. */
function SelectAfter(state: ITabState, step: 1 | -1): ITabState {
    const tabs = OpenTabs(state);
    const place = tabs.findIndex(tab => tab.Id === state.SelectedId);
    return Select(state, tabs[PlaceAfter(place, step, tabs.length)]);
}

/** The tabs of a new window: one tab. */
export function FirstTab(): ITabState {
    return WithSelectedNewTabAt({
        Tabs: [],
        ClosedIds: [],
        SelectedId: 0,
        UsedIds: [],
        Arrangement: MiddleAlone(),
        PageCalls: 0,
        LastArrangements: {},
        NextId: 1,
    }, 0);
}

/** Adds a tab after the others and selects it. */
export function AddTab(state: ITabState): ITabState {
    return WithSelectedNewTabAt(state, state.Tabs.length);
}

/** Selects the open tab of the number. */
export function SelectTab(state: ITabState, id: number): ITabState {
    return Select(state, OpenTabs(state).find(tab => tab.Id === id));
}

/** Selects the open tab of the number, into whose page the user went. The window stays in place. */
export function UseTab(state: ITabState, id: number): ITabState {
    return id === state.SelectedId ? state : InPlace(before => SelectTab(before, id))(state);
}

/** Selects the open tab at the place, counted from 0, or changes nothing when fewer are open. */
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
 * Selects a tab in the place of the selected one, which closed at the place among the tabs. After a docked tab that is
 * the tab in the middle. Otherwise it is the next open tab that is not docked, else the last one before it, else a new
 * tab right after it.
 */
function SelectAfterClose(state: ITabState, place: number): ITabState {
    const candidates = OpenTabs(state).filter(tab => IsDocked(state, state.SelectedId)
        ? tab.Id === MiddleTabId(state) : !IsDocked(state, tab.Id));
    const next = TabNear(state, place, candidates);
    return next === undefined ? WithSelectedNewTabAt(state, place + 1) : Select(state, next);
}

/**
 * Closes the open tab of the number, which can still come back to its place, and selects another one when it was the
 * selected one. A new tab opens in the middle when only docked tabs are left.
 */
export function CloseTab(state: ITabState, id: number): ITabState {
    if (!OpenTabs(state).some(tab => tab.Id === id)) {
        return state;
    }

    const place = state.Tabs.findIndex(tab => tab.Id === id);
    const closed: ITabState = { ...state, ClosedIds: [...state.ClosedIds, id] };
    return id === state.SelectedId ? SelectAfterClose(closed, place) : WithMiddleTab(closed, place + 1);
}

/** The numbers of the open tabs but the one of the number, in the order of the strip. */
export function OtherIds(state: ITabState, id: number): readonly number[] {
    return OpenTabs(state).map(tab => tab.Id).filter(other => other !== id);
}

/** The numbers of the open tabs to the right of the tab of the number, in the order of the strip. */
export function IdsAfter(state: ITabState, id: number): readonly number[] {
    const ids = OpenTabs(state).map(tab => tab.Id);
    return ids.slice(ids.indexOf(id) + 1);
}

/** Brings back the closed tab of the number to its place and selects it. */
export function RestoreTab(state: ITabState, id: number): ITabState {
    return state.ClosedIds.includes(id)
        ? WithSelected({ ...state, ClosedIds: state.ClosedIds.filter(closedId => closedId !== id) }, id) : state;
}

/** The change without its call for the page of the tab that it selects, so that the window stays where it is. */
export function InPlace(change: TabChange): TabChange {
    return state => ({ ...change(state), PageCalls: state.PageCalls });
}

/** Forgets the closed tab of the number, which cannot come back any more. */
export function ForgetTab(state: ITabState, id: number): ITabState {
    return state.ClosedIds.includes(id) ? {
        ...state,
        Tabs: state.Tabs.filter(tab => tab.Id !== id),
        ClosedIds: state.ClosedIds.filter(closedId => closedId !== id),
        UsedIds: state.UsedIds.filter(usedId => usedId !== id),
        Arrangement: WithoutTab(state.Arrangement, id),
    } : state;
}

/** Moves the tab of the number to the place among the tabs, counted from 0, or changes nothing for a missing tab. */
export function MoveTab(state: ITabState, id: number, place: number): ITabState {
    const from = state.Tabs.findIndex(tab => tab.Id === id);
    const tab = state.Tabs[from];
    return tab === undefined || from === place
        ? state : { ...state, Tabs: state.Tabs.toSpliced(from, 1).toSpliced(place, 0, tab) };
}

/**
 * Moves the tab of the number by the places among the tabs to the right, below 0 for the left. Changes nothing for a
 * missing tab or when the tabs end before.
 */
export function MoveTabBy(state: ITabState, id: number, places: number): ITabState {
    const place = state.Tabs.findIndex(tab => tab.Id === id) + places;
    return state.Tabs[place] === undefined ? state : MoveTab(state, id, place);
}

/** Makes the change to the tab of the number. */
function ChangeTab(state: ITabState, id: number, change: (tab: ITab) => ITab): ITabState {
    return { ...state, Tabs: state.Tabs.map(tab => tab.Id === id ? change(tab) : tab) };
}

/** Puts the text into the search box of the tab of the number. */
export function SearchIn(state: ITabState, id: number, text: string): ITabState {
    return ChangeTab(state, id, tab => ({ ...tab, SearchText: text }));
}

/** Opens the page in the tab of the number, in the place of the present page and its history. */
export function OpenPage(state: ITabState, id: number, page: PageName): ITabState {
    return ChangeTab(state, id, tab => ({ ...tab, Page: NewPage(state, page) }));
}

/** Changes the history of the page in the tab of the number. */
export function ChangeHistory(state: ITabState, id: number, change: HistoryChange): ITabState {
    return ChangeTab(state, id, tab => ({ ...tab, Page: { ...tab.Page, History: change(tab.Page.History) } }));
}

/**
 * Changes the arrangement of the page in the tab of the number. The page then opens with it in other tabs, unless the
 * change is a passing one of a drag that goes on. Changes nothing for a missing tab.
 */
export function ChangeArrangement(state: ITabState, id: number, change: ArrangementChange,
    isPassing = false): ITabState {
    const page = state.Tabs.find(tab => tab.Id === id)?.Page;

    if (page === undefined) {
        return state;
    }

    const arrangement = change(page.Arrangement);
    const changed = ChangeTab(state, id, tab => ({ ...tab, Page: { ...page, Arrangement: arrangement } }));
    return isPassing
        ? changed : { ...changed, LastArrangements: { ...state.LastArrangements, [page.Name]: arrangement } };
}