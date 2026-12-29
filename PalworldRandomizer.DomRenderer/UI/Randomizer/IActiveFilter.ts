import type { FilterChoice } from "./FilterChoice.ts";
import type { FilterName } from "./FilterName.ts";
import type { IFilterValue } from "./IFilterValue.ts";

/** A value that the user chose in a filter. */
export interface IActiveFilter {
    /** The filter. */
    readonly Filter: FilterName;

    /** The value. */
    readonly Value: IFilterValue;

    /** What the user chose for it. */
    readonly Choice: FilterChoice;
}