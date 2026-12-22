import { Activity, type ReactNode } from "react";
import { useStore } from "zustand";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import { NewTabPage } from "./NewTabPage.tsx";

/** What the page area shows. */
interface IPageAreaProperties {
    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The page of the selected tab. The pages of the other tabs stay hidden, so that each keeps its caret. */
export function PageArea(properties: IPageAreaProperties): ReactNode {
    const tabs = properties.Tabs;
    const state = useStore(tabs.State);
    return <div className="page-area">
        {state.Tabs.map(tab => <Activity key={tab.Id} mode={tab.Id === state.SelectedId ? "visible" : "hidden"}>
            <NewTabPage SearchText={tab.SearchText} Texts={properties.Texts} OnSearch={text => {
                tabs.SearchIn(tab.Id, text);
            }} />
        </Activity>)}
    </div>;
}