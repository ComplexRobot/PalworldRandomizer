import type { FilterName } from "./FilterName.ts";
import type { IFilterValue } from "./IFilterValue.ts";

/** A filter that has at least one value in the loaded game. */
export interface IMemberFilter {
    /** What it looks at. */
    readonly Name: FilterName;

    /** The word of the game for its heading in the language of the app, or null when the page needs its own text. */
    readonly Heading: string | null;

    /** Every value that a member can have, each once, in the order for the page. */
    readonly Values: readonly IFilterValue[];
}