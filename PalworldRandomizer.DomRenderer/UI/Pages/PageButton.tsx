import { type ReactNode, useId } from "react";
import { DropSecondClick } from "../Shared/SecondClick.ts";
import { SymbolText } from "../Shared/SymbolText.tsx";
import type { Texts } from "../Texts/Texts.ts";
import type { AppPage } from "./AppPage.ts";
import { PageSymbol } from "./PageSymbol.ts";
import { PageDescription, PageTitle } from "./PageTexts.ts";

/** What a page button shows and does. */
interface IPageButtonProperties {
    /** The page that the button offers. */
    readonly Page: AppPage;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Acts on a click. */
    readonly OnClick: () => void;
}

/**
 * A button of the New Tab page: the symbol of a page and its title, with its description below the title. The page that
 * it opens takes its place.
 */
export function PageButton(properties: IPageButtonProperties): ReactNode {
    const { Page: page, Texts: texts } = properties;
    const titleId = useId();
    const descriptionId = useId();
    return <button type="button" className="page-button" aria-labelledby={titleId} aria-describedby={descriptionId}
        onClick={event => {
            DropSecondClick(event.nativeEvent);
            properties.OnClick();
        }}>
        <SymbolText Name={PageSymbol(page)} />
        <span className="page-button-texts">
            <span className="page-button-title" id={titleId}>{PageTitle(page, texts)}</span>
            <span className="page-button-description" id={descriptionId}>{PageDescription(page, texts)}</span>
        </span>
    </button>;
}