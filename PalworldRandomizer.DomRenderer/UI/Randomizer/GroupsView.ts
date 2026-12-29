import type { IGroupsView } from "./IGroupsView.ts";
import type { IMemberQuery } from "./IMemberQuery.ts";
import type { MemberKind } from "./MemberKind.ts";
import { FirstQuery } from "./MemberQuery.ts";

/** What shows first of the members of the kind: every group, closed. */
export function FirstGroupsView(kind: MemberKind): IGroupsView {
    return { Query: FirstQuery(kind), Game: null, ShowsFilters: false, Opened: new Set(), Closed: new Set() };
}

/** Whether the text searches for anything, which spaces alone do not. */
export function IsSearching(searchText: string): boolean {
    return searchText.trim() !== "";
}

/** The names with this one among them, or without it. */
function With(names: ReadonlySet<string>, name: string, isAmong: boolean): ReadonlySet<string> {
    const others = [...names].filter(other => other !== name);
    return new Set(isAmong ? [...others, name] : others);
}

/** The view with another query, of which the search and the filters open each group with a match. */
export function WithQuery(view: IGroupsView, query: IMemberQuery): IGroupsView {
    const isSameChoice = query.SearchText === view.Query.SearchText && query.Chosen === view.Query.Chosen;
    return { ...view, Query: query, Closed: isSameChoice ? view.Closed : new Set() };
}

/** Whether the group is open while a search or a filter leaves members out, or while nothing does. */
export function IsGroupOpen(view: IGroupsView, isFiltering: boolean, group: string): boolean {
    return isFiltering ? !view.Closed.has(group) : view.Opened.has(group);
}

/** The view after the user opened or closed the group. While something filters, this counts only until it changes. */
export function WithGroupOpen(view: IGroupsView, isFiltering: boolean, group: string, isOpen: boolean): IGroupsView {
    return isFiltering ? { ...view, Closed: With(view.Closed, group, !isOpen) }
        : { ...view, Opened: With(view.Opened, group, isOpen) };
}