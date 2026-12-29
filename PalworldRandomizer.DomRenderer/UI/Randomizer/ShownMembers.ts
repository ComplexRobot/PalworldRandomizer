import { MatchesSearch } from "../Shared/MatchesSearch.ts";
import type { ChosenValues } from "./ChosenValues.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import type { IActiveFilter } from "./IActiveFilter.ts";
import type { IFilteredMember } from "./IFilteredMember.ts";
import type { IMemberFacts } from "./IMemberFacts.ts";
import type { IMemberQuery } from "./IMemberQuery.ts";
import { MatchesFilters } from "./MatchesFilters.ts";
import { ChoiceOf } from "./MemberQuery.ts";

/**
 * Each value with a choice that the loaded game offers, in the order in which the page offers them. A value that only
 * another game had filters nothing.
 */
export function ActiveFiltersOf(facts: IMemberFacts, chosen: ChosenValues): readonly IActiveFilter[] {
    return facts.Filters.flatMap(({ Name: name, Values: values }) =>
        values.flatMap(value => {
            const choice = ChoiceOf(chosen, name, value.Value);
            return choice === null ? [] : [{ Filter: name, Value: value, Choice: choice }];
        }));
}

/** Whether the text searches for anything, which spaces alone do not. */
function IsSearching(searchText: string): boolean {
    return searchText.trim() !== "";
}

/** Whether the search or a filter can hide a member. */
export function IsFiltering(facts: IMemberFacts, query: IMemberQuery): boolean {
    return IsSearching(query.SearchText) || ActiveFiltersOf(facts, query.Chosen).length > 0;
}

/** Whether the member has the value of the filter, where the query tells who is selected. */
function HasValue(member: IFilteredMember, { Filter: filter, Value: value }: IActiveFilter,
    query: IMemberQuery): boolean {
    return filter === "Selected" ? query.HeldOn.has(member.Name)
        : member.Values.get(filter)?.includes(value.Value) === true;
}

/** The test whether a member matches the search and the filters. */
function MatchesQuery(facts: IMemberFacts, query: IMemberQuery): (member: IFilteredMember) => boolean {
    const isFound = MatchesSearch(query.SearchText);
    const matches = MatchesFilters(ActiveFiltersOf(facts, query.Chosen));
    return member => matches(filter => HasValue(member, filter, query)) && member.SearchTexts.some(isFound);
}

/** The names of the members that show, by their groups, in the order of the query. A group without any is missing. */
export function ShownMembers(facts: IMemberFacts, query: IMemberQuery): GroupMembers {
    const shown = facts.MembersBy(query.Order, query.IsReversed).filter(MatchesQuery(facts, query));
    return new Map(Array.from(Map.groupBy(shown, member => member.Group),
        ([group, members]) => [group, members.map(member => member.Name)] as const));
}