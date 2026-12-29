import type { FilterName } from "./FilterName.ts";

/** A member of a group with what the search and the filters look at. */
export interface IFilteredMember {
    /** The key of the area or the symbol of the character, by which the settings know it. */
    readonly Name: string;

    /** The internal name of the setting of its group. */
    readonly Group: string;

    /** The texts in which the search finds it. */
    readonly SearchTexts: readonly string[];

    /** Its values for each filter of its kind, apart from the filter for the selected members. */
    readonly Values: ReadonlyMap<FilterName, readonly string[]>;
}