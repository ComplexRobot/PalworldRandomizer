import type { ChangedQuery } from "./MemberQuery.ts";

/** What the user changes of a query: the search, the filters or the order. */
export type QueryChange = Parameters<typeof ChangedQuery>[1];