import type { IGroupsView } from "./IGroupsView.ts";

/** What shows first: every group, closed. */
export const FirstGroupsView: IGroupsView = { SearchText: "", Opened: new Set(), Closed: new Set() };

/** Whether the text searches for anything, which spaces alone do not. */
export function IsSearching(searchText: string): boolean {
    return searchText.trim() !== "";
}

/** The names with this one among them, or without it. */
function With(names: ReadonlySet<string>, name: string, isAmong: boolean): ReadonlySet<string> {
    const others = [...names].filter(other => other !== name);
    return new Set(isAmong ? [...others, name] : others);
}

/** The view with another text in the search box, whose search opens each group with a match. */
export function WithSearch(view: IGroupsView, searchText: string): IGroupsView {
    return { ...view, SearchText: searchText, Closed: new Set() };
}

/** Whether the group is open while the list shows the result of the search. */
export function IsGroupOpen(view: IGroupsView, searchText: string, group: string): boolean {
    return IsSearching(searchText) ? !view.Closed.has(group) : view.Opened.has(group);
}

/** The view after the user opened or closed the group. During a search, this counts only until the next one. */
export function WithGroupOpen(view: IGroupsView, group: string, isOpen: boolean): IGroupsView {
    return IsSearching(view.SearchText) ? { ...view, Closed: With(view.Closed, group, !isOpen) }
        : { ...view, Opened: With(view.Opened, group, isOpen) };
}