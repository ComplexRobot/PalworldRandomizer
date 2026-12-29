import type { FilterName } from "./FilterName.ts";

/** The values that the user chose in each filter. A filter without any is missing. */
export type ChosenValues = ReadonlyMap<FilterName, ReadonlySet<string>>;