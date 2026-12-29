import type { IGameLists } from "../Host/IGameLists.js";
import type { IMemberQuery } from "./IMemberQuery.ts";

/** What the user looks for in a list of groups, in which order, and which of the groups are open. */
export interface IGroupsView {
    /** The search, the filters and the order. */
    readonly Query: IMemberQuery;

    /** The lists of the game for which the query holds who is on, or null before the first ones. */
    readonly Game: IGameLists | null;

    /** Whether the choice of the filters shows. */
    readonly ShowsFilters: boolean;

    /** The internal names of the groups that are open while nothing filters the list. */
    readonly Opened: ReadonlySet<string>;

    /** The internal names of the groups that the user closed since the last change of the search or the filters. */
    readonly Closed: ReadonlySet<string>;
}