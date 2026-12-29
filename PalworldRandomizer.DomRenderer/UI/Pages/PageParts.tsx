import { type ReactNode, useLayoutEffect, useRef } from "react";
import { PartNames } from "../Docking/ArrangementRules.ts";
import type { ChangeHandler } from "../Docking/ChangeHandler.ts";
import { DockedParts } from "../Docking/DockedParts.tsx";
import type { IDockedPart } from "../Docking/IDockedPart.ts";
import type { IHistoryEntry } from "../History/IHistoryEntry.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IPage } from "./IPage.ts";
import { FirstArrangement, MainPartName } from "./PageArrangement.ts";
import { TakeLostFocus } from "./PageFocus.ts";
import type { PanelContents } from "./PanelContents.ts";
import type { ScrollPlaces } from "./ScrollPlaces.ts";

/** What the parts of a page show and do. */
interface IPagePartsProperties {
    /** The content of the main part. */
    readonly children: ReactNode;

    /** The page. */
    readonly Page: IPage;

    /** What the panels hold. */
    readonly Panels: PanelContents;

    /** How far the categories of the tab are scrolled. */
    readonly Scroll: ScrollPlaces;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement of the page. */
    readonly OnChange: ChangeHandler;
}

/**
 * The main part of a page and its panels, which keep the order of the first arrangement. The main part shows a category
 * where the user left it in this tab, and takes the focus while it shows one. It shows an entry of the history without
 * a category from its top.
 */
export function PageParts(properties: IPagePartsProperties): ReactNode {
    const { Page: page, Scroll: scroll, Texts: texts } = properties;
    const entry = page.History.Current;
    const main = useRef<HTMLDivElement>(null);
    const shownEntry = useRef<IHistoryEntry | null>(null);
    useLayoutEffect(() => {
        const scroller = main.current?.parentElement ?? null;

        if (main.current === null || scroller === null || shownEntry.current === entry) {
            return;
        }

        const isOpening = shownEntry.current === null;
        shownEntry.current = entry;
        scroll.ShowContent(scroller, entry.Category ?? null);

        if (!isOpening) {
            TakeLostFocus(main.current);
        }
    }, [entry, scroll]);
    const contents: Readonly<Record<string, ReactNode>> = properties.Panels;
    const parts = PartNames(FirstArrangement(page.Name)).map((name): IDockedPart => name === MainPartName
        ? {
            Name: name, Title: null, TakesFocus: entry.Category !== undefined,
            Content: <div className="main-part" ref={main}>{properties.children}</div>,
        }
        : { Name: name, Title: TextOf(texts, `${name}PanelName`), Content: contents[name] ?? null });
    return <DockedParts Arrangement={page.Arrangement} Parts={parts} MainSubject={entry} Texts={texts}
        OnChange={properties.OnChange} />;
}