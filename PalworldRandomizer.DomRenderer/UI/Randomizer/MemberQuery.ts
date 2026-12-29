import type { ChosenValues } from "./ChosenValues.ts";
import type { FilterName } from "./FilterName.ts";
import type { IMemberQuery } from "./IMemberQuery.ts";
import type { MemberKind } from "./MemberKind.ts";

/** What a list shows first: every member, in the default order. */
export function FirstQuery(kind: MemberKind): IMemberQuery {
    return {
        SearchText: "", Chosen: new Map(), Order: kind === "areas" ? "Name" : "Palpedia", IsReversed: false,
        HeldOn: new Set(),
    };
}

/** The query after a change of the user, while the members with the names in the last argument are on. */
export function ChangedQuery(query: IMemberQuery, change: Partial<Omit<IMemberQuery, "HeldOn">>,
    on: ReadonlySet<string>): IMemberQuery {
    return { ...query, ...change, HeldOn: on };
}

/** The chosen values with this one of the filter among them, or without it. */
export function WithValue(chosen: ChosenValues, filter: FilterName, value: string, isChosen: boolean): ChosenValues {
    const others = [...chosen.get(filter) ?? []].filter(other => other !== value);
    const changed = new Map(chosen).set(filter, new Set(isChosen ? [...others, value] : others));
    return new Map([...changed].filter(([, values]) => values.size > 0));
}