/** An entry of the history of a page. Two entries with the same text are different entries. */
export interface IHistoryEntry {
    /** The text that names the entry among the others, or null when it goes by the name of its page. */
    readonly Text: string | null;
}