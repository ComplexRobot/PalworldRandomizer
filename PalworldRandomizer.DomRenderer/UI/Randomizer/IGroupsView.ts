/** What the user searches for in a category with groups, and which of the groups are open. */
export interface IGroupsView {
    /** The text in the search box. */
    readonly SearchText: string;

    /** The internal names of the groups that are open while the user searches for nothing. */
    readonly Opened: ReadonlySet<string>;

    /** The internal names of the groups that the user closed since the last change of the search. */
    readonly Closed: ReadonlySet<string>;
}