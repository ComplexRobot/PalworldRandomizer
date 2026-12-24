import type { ReactNode } from "react";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { AppPage } from "./AppPage.ts";
import { MatchingPages } from "./MatchingPages.ts";
import { PageButton } from "./PageButton.tsx";

/** What the New Tab page shows and does. */
interface INewTabPageProperties {
    /** The text in the search box. */
    readonly SearchText: string;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes the text that an edit leaves in the search box. */
    readonly OnSearch: (text: string) => void;

    /** Opens the page that the user chose. */
    readonly OnOpen: (page: AppPage) => void;
}

/**
 * The New Tab page: its search box and a button for each page of the app that matches the search. A screen reader tells
 * the text for a search without a match, because its element is there before the text.
 */
export function NewTabPage(properties: INewTabPageProperties): ReactNode {
    const texts = properties.Texts;
    const hint = TextOf(texts, "SearchPagesHint");
    const pages = MatchingPages(properties.SearchText, texts);
    return <div className="new-tab-page">
        <input type="text" className="text-box search-box" aria-label={hint} placeholder={hint}
            value={properties.SearchText} spellCheck={false} autoCorrect="off" autoComplete="off" onChange={event => {
                properties.OnSearch(event.target.value);
            }} />
        <div className="page-buttons">
            {pages.map(page => <PageButton key={page} Page={page} Texts={texts} OnClick={() => {
                properties.OnOpen(page);
            }} />)}
        </div>
        <p className="no-matching-pages" role="status">{pages.length === 0 && TextOf(texts, "NoMatchingPages")}</p>
    </div>;
}