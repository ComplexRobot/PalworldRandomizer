import type { ReactNode } from "react";
import { useStore } from "zustand";
import { PageSymbol } from "../Pages/PageSymbol.ts";
import { PageTitle } from "../Pages/PageTexts.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { DockedEdge } from "./DockedTabs.ts";
import { TabPressHandler } from "./DragHandlers.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import type { ITabDrag } from "./ITabDrag.ts";
import { TabOf } from "./SelectedTab.ts";
import { Tab } from "./Tab.tsx";
import { CloseElementId, TabElementId } from "./TabElementId.ts";

/** What an open tab shows and acts on. */
interface IOpenTabProperties {
    /** The number of the tab. */
    readonly Id: number;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The drag of a tab in the strip. */
    readonly Drag: ITabDrag;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes the entry of the tab when it leaves the strip while one of its controls shows the keyboard focus. */
    readonly OnFocusedLeave: (entry: Element) => void;
}

/** The open tab of the number. It follows only what it shows, so that typing in a search box does not draw it anew. */
export function OpenTab(properties: IOpenTabProperties): ReactNode {
    const { Id: id, Tabs: tabs, Texts: texts } = properties;
    const page = useStore(tabs.State, state => TabOf(state, id).Page.Name);
    const isSelected = useStore(tabs.State, state => state.SelectedId === id);
    const edge = useStore(tabs.State, state => DockedEdge(state, id));
    const title = PageTitle(page, texts);
    return <Tab ElementId={TabElementId(id)} Title={title} Symbol={PageSymbol(page)} CloseId={CloseElementId(id)}
        CloseName={`${TextOf(texts, "CloseTabButtonName")} ${title}`} IsSelected={isSelected}
        Docked={edge === null ? null : { Edge: edge, Text: TextOf(texts, `DockedTab${edge}Text`) }}
        OnFocusedLeave={properties.OnFocusedLeave}
        OnPointer={TabPressHandler(properties.Drag, id)}
        OnSelect={isByPointer => {
            tabs.Select(id, isByPointer);
        }}
        OnClose={isByPointer => {
            tabs.Close(id, isByPointer);
        }}
        OnMove={places => {
            tabs.MoveBy(id, places);
        }} />;
}