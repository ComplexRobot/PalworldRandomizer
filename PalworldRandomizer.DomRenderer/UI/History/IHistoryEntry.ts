import type { PageCategory } from "../Settings/PageCategory.ts";

/** An entry of the history of a page. Two entries with the same text are different entries. */
export interface IHistoryEntry {
    /** The text that names the entry among the others, or null when it goes by the title of its category or page. */
    readonly Text: string | null;

    /** The category that the page shows at the entry. An entry of a page without categories has none. */
    readonly Category?: PageCategory;
}