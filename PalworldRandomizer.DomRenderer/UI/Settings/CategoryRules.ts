import type { HistoryChange } from "../History/HistoryChange.ts";
import { Visit } from "../History/HistoryRules.ts";
import type { IHistory } from "../History/IHistory.ts";
import type { IHistoryEntry } from "../History/IHistoryEntry.ts";
import type { PageName } from "../Pages/PageName.ts";
import { RandomizerCategories } from "../Randomizer/RandomizerCategory.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { PageCategories } from "./PageCategories.ts";
import type { PageCategory } from "./PageCategory.ts";
import { SettingsCategories } from "./SettingsCategory.ts";

/** The categories of each page that has some. */
const _categories: Readonly<Partial<Record<PageName, PageCategories>>> = {
    RandomizerSettings: RandomizerCategories,
    Settings: SettingsCategories,
};

/** The first entry in the history of the page. That of a page with categories shows the first one. */
export function FirstEntry(page: PageName): IHistoryEntry {
    const categories = _categories[page];
    return categories === undefined ? { Text: null } : { Text: null, Category: categories[0] };
}

/**
 * The category that a page with the categories and the history shows, which is the first one when its entry names none
 * of them.
 */
export function CurrentCategory<Category extends PageCategory>(categories: PageCategories<Category>,
    history: IHistory): Category {
    const [first] = categories;
    return categories.find(category => category === history.Current.Category) ?? first;
}

/**
 * The change that opens the category as a new entry. The category that shows already adds none, but its entry becomes a
 * new object, so that the page shows the category from its top again.
 */
export function OpenCategory(category: PageCategory): HistoryChange {
    return history => history.Current.Category === category
        ? { ...history, Current: { ...history.Current } } : Visit(history, { Text: null, Category: category });
}

/** The title of the category. */
export function CategoryTitle(category: PageCategory, texts: Texts): string {
    return TextOf(texts, `${category}CategoryName`);
}