import type { ChosenValues } from "./ChosenValues.ts";
import type { FilterChoice } from "./FilterChoice.ts";
import type { FilterName } from "./FilterName.ts";
import type { IMemberQuery } from "./IMemberQuery.ts";
import type { MemberKind } from "./MemberKind.ts";
import type { QueryChange } from "./QueryChange.ts";

/** What a list shows first: every member, in the default order. */
export function FirstQuery(kind: MemberKind): IMemberQuery {
    return {
        SearchText: "", Chosen: new Map(), Order: kind === "areas" ? "Name" : "Palpedia", IsReversed: false,
        HeldOn: new Set(),
    };
}

/** The query after a change of the user, while the members with the names in the last argument are on. */
export function ChangedQuery(query: IMemberQuery, change: QueryChange, on: ReadonlySet<string>): IMemberQuery {
    return { ...query, ...change, HeldOn: on };
}

/** What the user chose for the value of the filter, or null for nothing. */
export function ChoiceOf(chosen: ChosenValues, filter: FilterName, value: string): FilterChoice | null {
    return chosen.get(filter)?.get(value) ?? null;
}

/** The choice after a click on a value: from nothing to included, to excluded and back to nothing. */
export function NextChoice(choice: FilterChoice | null): FilterChoice | null {
    if (choice === null) {
        return "Included";
    }

    return choice === "Included" ? "Excluded" : null;
}

/** The chosen values with this choice for the value of the filter, or with nothing for it. */
export function WithChoice(chosen: ChosenValues, filter: FilterName, value: string,
    choice: FilterChoice | null): ChosenValues {
    const others = [...chosen.get(filter) ?? []].filter(([other]) => other !== value);
    const values = new Map(choice === null ? others : [...others, [value, choice] as const]);
    const changed = new Map(chosen).set(filter, values);
    return new Map([...changed].filter(([, values]) => values.size > 0));
}