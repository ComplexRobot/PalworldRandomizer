import { Activity, type ReactNode } from "react";
import { useStore } from "zustand";
import type { ITab } from "../Tabs/ITab.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { TabElementId } from "../Tabs/TabElementId.ts";
import type { Texts } from "../Texts/Texts.ts";
import { NewTabPage } from "./NewTabPage.tsx";
import { PageAreaId } from "./PageAreaId.ts";
import { SettingsPage } from "./SettingsPage.tsx";

/** What the page area shows. */
interface IPageAreaProperties {
    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What the page of a tab shows and acts on. */
interface ITabPageProperties extends IPageAreaProperties {
    /** The tab that shows the page. */
    readonly Tab: ITab;
}

/** The page that is open in the tab. A page of the app that is not built yet is empty. */
function TabPage(properties: ITabPageProperties): ReactNode {
    const { Tab: tab, Tabs: tabs, Texts: texts } = properties;

    if (tab.Page.Name === "Settings") {
        return <SettingsPage Texts={texts} />;
    }

    if (tab.Page.Name !== "NewTab") {
        return null;
    }

    return <NewTabPage SearchText={tab.SearchText} Texts={texts}
        OnSearch={text => {
            tabs.SearchIn(tab.Id, text);
        }}
        OnOpen={page => {
            tabs.OpenPage(tab.Id, page);
        }} />;
}

/**
 * The page of the selected tab, a tab panel that goes by the title of the tab. The pages of the other tabs stay hidden,
 * so that each keeps its caret.
 */
export function PageArea(properties: IPageAreaProperties): ReactNode {
    const tabs = properties.Tabs;
    const state = useStore(tabs.State);
    return <div id={PageAreaId} className="page-area" role="tabpanel" aria-labelledby={TabElementId(state.SelectedId)}>
        {state.Tabs.map(tab => <Activity key={tab.Id} mode={tab.Id === state.SelectedId ? "visible" : "hidden"}>
            <TabPage Tab={tab} Tabs={tabs} Texts={properties.Texts} />
        </Activity>)}
    </div>;
}