import { MatchesSearch } from "../Shared/MatchesSearch.ts";
import type { ChosenValues } from "./ChosenValues.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import { IsSearching } from "./GroupsView.ts";
import type { IActiveFilter } from "./IActiveFilter.ts";
import type { IFilteredMember } from "./IFilteredMember.ts";
import type { IMemberFacts } from "./IMemberFacts.ts";
import type { IMemberQuery } from "./IMemberQuery.ts";

/**
 * Each chosen value that the loaded game offers, in the order in which the page offers them. A value that only another
 * game had filters nothing.
 */
export function ActiveFiltersOf(facts: IMemberFacts, chosen: ChosenValues): readonly IActiveFilter[] {
    return facts.Filters.flatMap(({ Name: name, Values: values }) =>
        values.filter(({ Value: value }) => chosen.get(name)?.has(value) === true)
            .map(value => ({ Filter: name, Value: value })));
}

/** Whether the search or a filter can hide a member. */
export function IsFiltering(facts: IMemberFacts, query: IMemberQuery): boolean {
    return IsSearching(query.SearchText) || ActiveFiltersOf(facts, query.Chosen).length > 0;
}

/** The test whether a member matches the search and, in each filter with a chosen value, at least one of these. */
function MatchesQuery(facts: IMemberFacts, query: IMemberQuery): (member: IFilteredMember) => boolean {
    const isFound = MatchesSearch(query.SearchText);
    const active = Map.groupBy(ActiveFiltersOf(facts, query.Chosen), ({ Filter: filter }) => filter);
    const filters = Array.from(active, ([filter, chosen]) =>
        [filter, new Set(chosen.map(({ Value: value }) => value.Value))] as const);
    return member => {
        const state = query.HeldOn.has(member.Name) ? "On" : "Off";
        return filters.every(([filter, chosen]) => filter === "State" ? chosen.has(state)
            : member.Values.get(filter)?.some(value => chosen.has(value)) === true) && member.SearchTexts.some(isFound);
    };
}

/** The names of the members that show, by their groups, in the order of the query. A group without any is missing. */
export function ShownMembers(facts: IMemberFacts, query: IMemberQuery): GroupMembers {
    const shown = facts.MembersBy(query.Order, query.IsReversed).filter(MatchesQuery(facts, query));
    return new Map(Array.from(Map.groupBy(shown, member => member.Group),
        ([group, members]) => [group, members.map(member => member.Name)] as const));
}