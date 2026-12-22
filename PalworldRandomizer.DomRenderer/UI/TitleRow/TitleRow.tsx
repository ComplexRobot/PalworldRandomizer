import type { ReactNode } from "react";
import type { IUIHost } from "../Host/IUIHost.js";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";

/** What the title row shows. */
interface ITitleRowProperties {
    /** The kind of build that shows the UI. */
    readonly BuildKind: IUIHost["BuildKind"];

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The title row: the title of the selected tab, which is that of the New Tab page, and the kind of build. */
export function TitleRow(properties: ITitleRowProperties): ReactNode {
    return <div className="title-row">
        <SymbolText Name="Grid" />
        <span className="title">{TextOf(properties.Texts, "NewTabPageName")}</span>
        <span className="build-kind">{TextOf(properties.Texts, `${properties.BuildKind}Build`)}</span>
    </div>;
}