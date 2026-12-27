import { type ReactNode, useLayoutEffect, useRef } from "react";
import type { ArrangementChange } from "../Docking/ArrangementChange.ts";
import { PartNames } from "../Docking/ArrangementRules.ts";
import { DockedParts } from "../Docking/DockedParts.tsx";
import type { IDockedPart } from "../Docking/IDockedPart.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IPage } from "./IPage.ts";
import { FirstArrangement, MainPartName } from "./PageArrangement.ts";
import { ShowFromTop } from "./ShowFromTop.ts";

/** What the parts of a page show and do. */
interface IPagePartsProperties {
    /** The content of the main part. */
    readonly children: ReactNode;

    /** The page. */
    readonly Page: IPage;

    /** What the panels hold, by their names. A panel that is not among them is empty. */
    readonly Panels: Readonly<Record<string, ReactNode>>;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement of the page. */
    readonly OnChange: (change: ArrangementChange) => void;
}

/**
 * The main part of a page and its panels, which keep the order of the first arrangement. The main part shows each new
 * entry of the history from its top.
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
    const parts = PartNames(FirstArrangement(page.Name)).map((name): IDockedPart => name === MainPartName
        ? { Name: name, Title: null, Content: <div className="main-part" ref={main}>{properties.children}</div> }
        : { Name: name, Title: TextOf(texts, `${name}PanelName`), Content: properties.Panels[name] ?? null });
    return <DockedParts Arrangement={page.Arrangement} Parts={parts} MainSubject={entry} Texts={texts}
        OnChange={properties.OnChange} />;
}