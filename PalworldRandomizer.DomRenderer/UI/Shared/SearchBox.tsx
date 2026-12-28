import { type ReactNode, useRef } from "react";
import { SymbolText } from "./SymbolText.tsx";

/** What a search box shows and does. */
interface ISearchBoxProperties {
    /** What the user can search for, which the empty box shows and which is its name. */
    readonly Hint: string;

    /** The text in the box. */
    readonly Text: string;

    /** The name of the button that empties the box. */
    readonly ClearLabel: string;

    /** Takes the text that an edit or the button leaves in the box. */
    readonly OnSearch: (text: string) => void;
}

/**
 * A search box, which has a button that empties it while it holds a text. The button goes with the text and leaves the
 * focus to the box. A page does not give the focus to a box of this type by itself, so that its keys scroll it first.
 */
export function SearchBox(properties: ISearchBoxProperties): ReactNode {
    const { Hint: hint, Text: text, OnSearch: onSearch } = properties;
    const box = useRef<HTMLInputElement>(null);
    return <div className="clearable-search">
        <input type="search" className="text-box search-box" aria-label={hint} placeholder={hint} value={text}
            spellCheck={false} autoCorrect="off" autoComplete="off" ref={box} onChange={event => {
                onSearch(event.target.value);
            }} />
        {text !== "" && <button type="button" className="flat-button clear-button" aria-label={properties.ClearLabel}
            onClick={() => {
                box.current?.focus();
                onSearch("");
            }}>
            <SymbolText Name="Dismiss" />
        </button>}
    </div>;
}