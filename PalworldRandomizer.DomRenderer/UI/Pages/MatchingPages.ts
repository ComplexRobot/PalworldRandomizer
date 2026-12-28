import { MatchesSearch } from "../Shared/MatchesSearch.ts";
import type { Texts } from "../Texts/Texts.ts";
import { type AppPage, AppPages } from "./AppPage.ts";
import { PageTitle } from "./PageTexts.ts";

/** The pages of the app whose title in the language of the texts matches the search, in their order. */
export function MatchingPages(searchText: string, texts: Texts): readonly AppPage[] {
    const matches = MatchesSearch(searchText);
    return AppPages.filter(page => matches(PageTitle(page, texts)));
}