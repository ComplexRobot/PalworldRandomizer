import type { IMemberQuery } from "./IMemberQuery.ts";

/** What the user changes of a query: the search, the filters or the order. */
export type QueryChange = Partial<Omit<IMemberQuery, "HeldOn">>;