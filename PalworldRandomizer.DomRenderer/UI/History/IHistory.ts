import type { IHistoryEntry } from "./IHistoryEntry.ts";

/** The history of a page: the entry that the page shows and those that the user can go to. */
export interface IHistory {
    /** The entries before the current one, nearest first. */
    readonly Behind: readonly IHistoryEntry[];

    /** The entry that the page shows. */
    readonly Current: IHistoryEntry;

    /** The entries after the current one, nearest first. */
    readonly Ahead: readonly IHistoryEntry[];
}