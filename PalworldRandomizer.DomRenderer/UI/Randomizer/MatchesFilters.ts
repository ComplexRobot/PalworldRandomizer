import type { FilterChoice } from "./FilterChoice.ts";
import type { IActiveFilter } from "./IActiveFilter.ts";

/** Whether a member has the value of the filter. */
type ValueTest = (filter: IActiveFilter) => boolean;

/**
 * The test whether a member with these values matches the active filters. A member with an excluded value never does.
 * Of the others, it needs at least one of the included values of each filter that has any.
 */
export function MatchesFilters(active: readonly IActiveFilter[]): (has: ValueTest) => boolean {
    /** The active filters with the choice. */
    function With(choice: FilterChoice): readonly IActiveFilter[] {
        return active.filter(filter => filter.Choice === choice);
    }

    const excluded = With("Excluded");
    const included = [...Map.groupBy(With("Included"), ({ Filter: filter }) => filter).values()];
    return has => !excluded.some(has) && included.every(values => values.some(has));
}