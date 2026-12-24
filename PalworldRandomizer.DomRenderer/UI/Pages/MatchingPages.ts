import type { Texts } from "../Texts/Texts.ts";
import { type AppPage, AppPages } from "./AppPage.ts";
import { PageTitle } from "./PageTexts.ts";

/**
 * The pages of the app whose title in the language of the texts holds the search text, in their order. Neither spaces
 * around the text count nor the case of the letters, whatever the language of the system.
 */
export function MatchingPages(searchText: string, texts: Texts): readonly AppPage[] {
    const searched = searchText.trim().toLowerCase();
    return AppPages.filter(page => PageTitle(page, texts).toLowerCase().includes(searched));
}