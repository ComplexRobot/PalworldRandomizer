import type { PageName } from "../Pages/PageName.ts";
import { PageTitle } from "../Pages/PageTexts.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IHistoryEntry } from "./IHistoryEntry.ts";

/** The title of an entry in the history of the page: the text of its own, or the title of the page when it has none. */
export function EntryTitle(entry: IHistoryEntry, page: PageName, texts: Texts): string {
    return entry.Text ?? PageTitle(page, texts);
}