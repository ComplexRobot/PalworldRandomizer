import type { ReactNode } from "react";
import type { ArrangementChange } from "../Docking/ArrangementChange.ts";
import { PartNames } from "../Docking/ArrangementRules.ts";
import { DockedParts } from "../Docking/DockedParts.tsx";
import type { IDockedPart } from "../Docking/IDockedPart.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IPage } from "./IPage.ts";
import { FirstArrangement, MainPartName } from "./PageArrangement.ts";

/** What the parts of a page show and do. */
interface IPagePartsProperties {
    /** The content of the main part. */
    readonly children: ReactNode;

    /** The page. */
    readonly Page: IPage;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement of the page. */
    readonly OnChange: (change: ArrangementChange) => void;
}

/** The main part of a page and its panels, which are empty so far. They keep the order of the first arrangement. */
export function PageParts(properties: IPagePartsProperties): ReactNode {
    const { Page: page, Texts: texts } = properties;
    const parts = PartNames(FirstArrangement(page.Name)).map((name): IDockedPart => name === MainPartName
        ? { Name: name, Title: null, Content: <div className="main-part">{properties.children}</div> }
        : { Name: name, Title: TextOf(texts, `${name}PanelName`), Content: null });
    return <DockedParts Arrangement={page.Arrangement} Parts={parts} Texts={texts} OnChange={properties.OnChange} />;
}