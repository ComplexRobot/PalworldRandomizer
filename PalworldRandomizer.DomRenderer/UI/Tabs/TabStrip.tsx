import { type ReactNode, useCallback, useLayoutEffect, useMemo, useRef } from "react";
import { useStore } from "zustand";
import { PageSymbol } from "../Pages/PageSymbol.ts";
import { PageTitle } from "../Pages/PageTexts.ts";
import { PressButton } from "../Shared/PressButton.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { StripDragHandlers, TabPressHandler } from "./DragHandlers.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import { StripEntry } from "./StripEntry.tsx";
import { Tab } from "./Tab.tsx";
import { TabDrag } from "./TabDrag.ts";
import { TabElementId } from "./TabElementId.ts";

/** What the tab strip shows and does. */
interface ITabStripProperties {
    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Acts on a double-click on the empty space of the strip. */
    readonly OnEmptySpaceDoubleClick: () => void;
}

/** The address of the app icon, relative to the page. */
const _iconAddress = "renderer/Pictures/Icon.ico";

/** Moves the focus to the tab near the place in the list: the first one from the place on, else the last one before. */
function FocusNear(list: Element, place: number): void {
    const tabs = Array.from(list.children, entry => entry.querySelector<HTMLElement>("[role=tab]"));
    const near = [...tabs.slice(place), ...tabs.slice(0, place).reverse()].find(tab => tab !== null);
    near?.focus({ focusVisible: true });
}

/** What an Undo item shows and does. */
interface IUndoItemProperties {
    /** The text of the item. */
    readonly Text: string;

    /** Brings back the closed tab. */
    readonly OnRestore: () => void;

    /** Takes the entry of the item when it leaves the strip while the item shows the keyboard focus. */
    readonly OnFocusedLeave: (entry: Element) => void;
}

/** The Undo item in the place of a closed tab. */
function UndoItem(properties: IUndoItemProperties): ReactNode {
    return <StripEntry IsSelected={false} OnFocusedLeave={properties.OnFocusedLeave}>
        <PressButton className="strip-button undo" OnPress={properties.OnRestore}>
            <SymbolText Name="ArrowUndo" />
            <span className="tab-title">{properties.Text}</span>
        </PressButton>
    </StripEntry>;
}

/**
 * The tab strip: the app icon, each open tab, an Undo item in the place of each closed tab that can still come back,
 * the plus and the empty space around them. The user drags a tab to another place. The keyboard focus of an entry that
 * leaves goes to a tab near its place.
 */
export function TabStrip(properties: ITabStripProperties): ReactNode {
    const { Tabs: tabs, Texts: texts } = properties;
    const state = useStore(tabs.State);
    const drag = useMemo(() => new TabDrag(tabs), [tabs]);
    const list = useRef<HTMLDivElement>(null);
    const leftPlace = useRef<number | null>(null);
    const noteLeftPlace = useCallback((entry: Element) => {
        leftPlace.current = Array.from(entry.parentElement?.children ?? []).indexOf(entry);
    }, []);
    useLayoutEffect(() => {
        if (list.current !== null && leftPlace.current !== null) {
            FocusNear(list.current, leftPlace.current);
            leftPlace.current = null;
        }
    });
    return <div className="tab-strip" role="presentation" onDoubleClick={event => {
        if (event.target === event.currentTarget || event.target === list.current) {
            properties.OnEmptySpaceDoubleClick();
        }
    }}>
        <img className="app-icon" src={_iconAddress} alt="" draggable={false} />
        <div role="tablist" className="tab-list" aria-label={TextOf(texts, "TabListName")} ref={list}
            {...StripDragHandlers(drag)}>
            {state.Tabs.map(({ Id: id, Page: page }) => state.ClosedIds.includes(id)
                ? <UndoItem key={`Undo ${String(id)}`} Text={TextOf(texts, "UndoClosedTab")}
                    OnFocusedLeave={noteLeftPlace}
                    OnRestore={() => {
                        tabs.Restore(id);
                    }} />
                : <Tab key={id} ElementId={TabElementId(id)} Title={PageTitle(page.Name, texts)}
                    Symbol={PageSymbol(page.Name)} CloseName={TextOf(texts, "CloseTabButtonName")}
                    IsSelected={id === state.SelectedId} OnFocusedLeave={noteLeftPlace}
                    onPointerDown={TabPressHandler(drag, id)}
                    OnSelect={() => {
                        tabs.Select(id);
                    }}
                    OnClose={() => {
                        tabs.Close(id);
                    }} />)}
            <PressButton className="strip-button" aria-label={TextOf(texts, "NewTabButtonName")} OnPress={() => {
                tabs.Add();
            }}>
                <SymbolText Name="Add" />
            </PressButton>
        </div>
    </div>;
}