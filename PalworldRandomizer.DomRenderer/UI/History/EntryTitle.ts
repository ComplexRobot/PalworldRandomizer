import type { PageName } from "../Pages/PageName.ts";
import { PageTitle } from "../Pages/PageTexts.ts";
import { CategoryTitle } from "../Settings/CategoryRules.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IHistoryEntry } from "./IHistoryEntry.ts";

/** The title of an entry in the history of the page: its own text, or else the title of its category or of the page. */
export function EntryTitle(entry: IHistoryEntry, page: PageName, texts: Texts): string {
    return entry.Text
        ?? (entry.Category === undefined ? PageTitle(page, texts) : CategoryTitle(entry.Category, texts));
}