import { type ReactNode, useLayoutEffect, useRef } from "react";
import { PartNames } from "../Docking/ArrangementRules.ts";
import type { ChangeHandler } from "../Docking/ChangeHandler.ts";
import { DockedParts } from "../Docking/DockedParts.tsx";
import type { IDockedPart } from "../Docking/IDockedPart.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IPage } from "./IPage.ts";
import { FirstArrangement, MainPartName } from "./PageArrangement.ts";
import type { PanelContents } from "./PanelContents.ts";
import { ShowFromTop } from "./ShowFromTop.ts";

/** What the parts of a page show and do. */
interface IPagePartsProperties {
    /** The content of the main part. */
    readonly children: ReactNode;

    /** The page. */
    readonly Page: IPage;

    /** What the panels hold. */
    readonly Panels: PanelContents;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement of the page. */
    readonly OnChange: ChangeHandler;
}

/**
 * The main part of a page and its panels, which keep the order of the first arrangement. The main part shows each new
 * entry of the history from its top, and takes the focus while it shows a category.
 */
export function PageParts(properties: IPagePartsProperties): ReactNode {
    const { Page: page, Texts: texts } = properties;
    const entry = page.History.Current;
    const main = useRef<HTMLDivElement>(null);
    const shownEntry = useRef(entry);
    useLayoutEffect(() => {
        if (main.current !== null && shownEntry.current !== entry) {
            shownEntry.current = entry;
            ShowFromTop(main.current);
        }
    }, [entry]);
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