import type { IHistory } from "./IHistory.ts";

/** A change of a history, which returns the same history when it changes nothing. */
export type HistoryChange = (history: IHistory) => IHistory;