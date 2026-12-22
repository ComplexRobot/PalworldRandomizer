import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { AppPage } from "./AppPages.ts";
import type { PageName } from "./PageName.ts";

/** The title of the page. */
export function PageTitle(page: PageName, texts: Texts): string {
    return TextOf(texts, `${page}PageName`);
}

/** What the New Tab page says about the page. */
export function PageDescription(page: AppPage, texts: Texts): string {
    return TextOf(texts, `${page}PageDescription`);
}