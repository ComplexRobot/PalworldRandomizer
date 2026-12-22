import type { ReactNode } from "react";
import { TextOf, type Texts } from "../Texts/Texts.ts";

/** What the New Tab page shows and does. */
interface INewTabPageProperties {
    /** The text in the search box. */
    readonly SearchText: string;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes the text that an edit leaves in the search box. */
    readonly OnSearch: (text: string) => void;
}

/** The New Tab page: its search box. */
export function NewTabPage(properties: INewTabPageProperties): ReactNode {
    const hint = TextOf(properties.Texts, "SearchPagesHint");
    return <div className="new-tab-page">
        <input type="text" className="search-box" aria-label={hint} placeholder={hint} value={properties.SearchText}
            onChange={event => {
                properties.OnSearch(event.target.value);
            }} />
    </div>;
}