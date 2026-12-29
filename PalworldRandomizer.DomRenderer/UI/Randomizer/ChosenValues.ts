import type { FilterChoice } from "./FilterChoice.ts";
import type { FilterName } from "./FilterName.ts";

/** What the user chose for the values of each filter. A value and a filter without a choice are missing. */
export type ChosenValues = ReadonlyMap<FilterName, ReadonlyMap<string, FilterChoice>>;