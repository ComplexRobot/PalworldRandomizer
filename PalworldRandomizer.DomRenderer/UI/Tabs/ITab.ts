import type { IPage } from "../Pages/IPage.ts";

/** A tab: the number that tells it from the others and what its page holds. */
export interface ITab {
    /** The number of the tab, which no other tab ever gets. */
    readonly Id: number;

    /** The page that is open in the tab. */
    readonly Page: IPage;

    /** The text in the search box of the tab's New Tab page. */
    readonly SearchText: string;
}