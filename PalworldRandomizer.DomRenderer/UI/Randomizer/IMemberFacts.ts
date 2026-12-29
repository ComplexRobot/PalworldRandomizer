import type { IFilteredMember } from "./IFilteredMember.ts";
import type { IMemberFilter } from "./IMemberFilter.ts";
import type { MemberOrder } from "./MemberOrder.ts";

/** What the page needs to sort and filter the areas or the characters of a loaded game in one language. */
export interface IMemberFacts {
    /** The orders that the user can choose, the default one first. */
    readonly Orders: readonly MemberOrder[];

    /** The filters that the user can choose, in the order for the page. */
    readonly Filters: readonly IMemberFilter[];

    /**
     * Every member in the order. Those without a value for it come last in both directions. Throws for an order that
     * these members do not have.
     */
    MembersBy(order: MemberOrder, isReversed: boolean): readonly IFilteredMember[];
}