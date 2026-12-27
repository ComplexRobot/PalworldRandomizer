import type { HistoryChange } from "../History/HistoryChange.ts";
import { Visit } from "../History/HistoryRules.ts";
import type { IHistory } from "../History/IHistory.ts";
import type { IHistoryEntry } from "../History/IHistoryEntry.ts";
import type { PageName } from "../Pages/PageName.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { SettingsCategories, type SettingsCategory } from "./SettingsCategory.ts";

/** The category that the Settings page shows until the user chooses one. */
const _firstCategory: SettingsCategory = SettingsCategories[0];

/** The first entry in the history of the page. That of the Settings page shows the first category. */
export function FirstEntry(page: PageName): IHistoryEntry {
    return page === "Settings" ? { Text: null, Category: _firstCategory } : { Text: null };
}

/** The category that the Settings page with the history shows, which is the first one when its entry names none. */
export function CurrentCategory(history: IHistory): SettingsCategory {
    return history.Current.Category ?? _firstCategory;
}

/**
 * The change that opens the category as a new entry. The category that shows already adds none, but its entry becomes a
 * new object, so that the page shows the category from its top again.
 */
export function OpenCategory(category: SettingsCategory): HistoryChange {
    return history => CurrentCategory(history) === category
        ? { ...history, Current: { ...history.Current } } : Visit(history, { Text: null, Category: category });
}

/** The title of the category. */
export function CategoryTitle(category: SettingsCategory, texts: Texts): string {
    return TextOf(texts, `${category}CategoryName`);
}