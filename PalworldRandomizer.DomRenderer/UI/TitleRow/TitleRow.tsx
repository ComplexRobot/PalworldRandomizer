import type { ReactNode } from "react";
import { useStore } from "zustand";
import type { IUIHost } from "../Host/IUIHost.js";
import { PageTitle } from "../Pages/PageTexts.ts";
import { SymbolText } from "../Shared/SymbolText.tsx";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { VersionText } from "./VersionText.ts";

/** What the title row shows. */
interface ITitleRowProperties {
    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The version of the app, with its build metadata if it has any. */
    readonly Version: string;

    /** The kind of build that shows the UI. */
    readonly BuildKind: IUIHost["BuildKind"];

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The title row: the title of the selected tab's page, the version of the app and the kind of build. */
export function TitleRow(properties: ITitleRowProperties): ReactNode {
    const { Tabs: tabs, Texts: texts } = properties;
    const { Page: page } = SelectedTab(useStore(tabs.State));
    return <div className="title-row">
        <SymbolText Name="Grid" />
        <span className="title">{PageTitle(page.Name, texts)}</span>
        <span className="version">{VersionText(properties.Version)}</span>
        <span className="build-kind">{TextOf(texts, `${properties.BuildKind}Build`)}</span>
    </div>;
}