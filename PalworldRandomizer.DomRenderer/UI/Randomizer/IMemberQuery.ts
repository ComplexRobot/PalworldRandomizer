import type { ChosenValues } from "./ChosenValues.ts";
import type { MemberOrder } from "./MemberOrder.ts";

/** What the user set to find members in a list. */
export interface IMemberQuery {
    /** The text in the search box. */
    readonly SearchText: string;

    /** What the user chose in the filters. */
    readonly Chosen: ChosenValues;

    /** What the members stand by. */
    readonly Order: MemberOrder;

    /** Whether they stand the other way round. */
    readonly IsReversed: boolean;

    /**
     * The names of the members that were on when the user last changed the search, a filter or the order, or when the
     * game was loaded, whichever came later. The filter for the selected members goes by these, so that a member that
     * the user turns on or off stays in its place.
     */
    readonly HeldOn: ReadonlySet<string>;
}