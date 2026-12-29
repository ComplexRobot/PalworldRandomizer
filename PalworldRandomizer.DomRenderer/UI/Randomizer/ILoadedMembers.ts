import type { GroupMembers } from "./GroupMembers.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { IMemberFacts } from "./IMemberFacts.ts";

/** What a list shows of the loaded game: the members that match the search and the filters. */
export interface ILoadedMembers {
    /** The orders and the filters that the list offers. */
    readonly Facts: IMemberFacts;

    /** Whether the search or a filter leaves members out. */
    readonly IsFiltering: boolean;

    /** The names of the members that match, by their groups. A group without one is missing. */
    readonly Names: GroupMembers;

    /** What the tiles of the same members show, in the same order. */
    readonly Groups: ReadonlyMap<string, readonly IListedMember[]>;
}