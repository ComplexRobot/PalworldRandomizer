import {
    type MouseEventHandler, type ReactNode, type Ref, useCallback, useEffect, useLayoutEffect, useRef,
} from "react";
import { useStore } from "zustand";
import { useShallow } from "zustand/react/shallow";
import type { IGameFilesCommands } from "../GameFiles/IGameFilesCommands.ts";
import { IsLeftPress } from "../Shared/MouseButtons.ts";
import { PressButton } from "../Shared/PressButton.tsx";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { MoveDraggedTab, StripDragHandlers, WatchDrag } from "./DragHandlers.ts";
import { EntryPlace } from "./EntryPlace.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import { OpenTab } from "./OpenTab.tsx";
import { PlusButton } from "./PlusButton.tsx";
import { DropStrayClicks } from "./StrayClicks.ts";
import { StripEntry } from "./StripEntry.tsx";
import { LeaveFocusInPage } from "./StripFocus.ts";
import type { TabDrag } from "./TabDrag.ts";
import { CloseElementId, PlusElementId, TabElementId, UndoElementId } from "./TabElementId.ts";
import { OpenTabs, TabNear } from "./TabRules.ts";

/** What the tab strip shows and does. */
interface ITabStripProperties {
    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The game files of the window, which can highlight the plus, or null when the host offers none. */
    readonly GameFiles: IGameFilesCommands | null;

    /** The drag of a tab. */
    readonly Drag: TabDrag;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes each press of the left button on the empty space of the strip, where it hits no control. */
    readonly OnEmptySpacePress: (press: MouseEvent) => void;

    /** Opens the context menu of the strip or of one of its entries. */
    readonly onContextMenu: MouseEventHandler<HTMLElement>;

    /** Takes the element of the strip. */
    readonly ref?: Ref<HTMLDivElement>;
}

/** The address of the app icon, relative to the page. */
const _iconAddress = "Assets/Pictures/Icon.ico";

/** Moves the focus to the open tab near the place among the tabs of the strip. */
function FocusNear(tabs: ITabCommands, place: number): void {
    const near = TabNear(tabs.State.getState(), place);

    if (near !== undefined) {
        document.getElementById(TabElementId(near.Id))?.focus({ focusVisible: true });
    }
}

/** What an Undo item shows and does. */
interface IUndoItemProperties {
    /** The id of the element of the item. */
    readonly ElementId: string;

    /** The text of the item. */
    readonly Text: string;

    /** Brings back the closed tab, by a pointer or by the keyboard. */
    readonly OnRestore: (isByPointer: boolean) => void;

    /** Takes the entry of the item when it leaves the strip while the item shows the keyboard focus. */
    readonly OnFocusedLeave: (entry: Element) => void;
}

/** The Undo item in the place of a closed tab. */
function UndoItem(properties: IUndoItemProperties): ReactNode {
    return <StripEntry IsSelected={false} OnFocusedLeave={properties.OnFocusedLeave}>
        <PressButton id={properties.ElementId} className="strip-button undo" OnPress={properties.OnRestore}>
            <SymbolText Name="ArrowUndo" />
            <span className="tab-title">{properties.Text}</span>
        </PressButton>
    </StripEntry>;
}

/**
 * The tab strip: the app icon, each open tab, an Undo item in the place of each closed tab that can still come back,
 * the plus and the empty space around them. The user drags a tab to another place or onto the pages. A press of the
 * mouse leaves the keyboard focus in the page, and the focus of an entry that leaves goes to a tab near its place. ARIA
 * allows a tab list nothing but tabs, so an empty group beside the list owns the buttons for assistive technology.
 */
export function TabStrip(properties: ITabStripProperties): ReactNode {
    const { Tabs: tabs, Drag: drag, Texts: texts, ref: strip } = properties;
    const ids = useStore(tabs.State, useShallow(state => state.Tabs.map(tab => tab.Id)));
    const openIds = useStore(tabs.State, useShallow(state => OpenTabs(state).map(tab => tab.Id)));
    const buttonIds = ids.map(id => openIds.includes(id) ? CloseElementId(id) : UndoElementId(id));
    const list = useRef<HTMLDivElement>(null);
    const leftPlace = useRef<number | null>(null);
    const noteLeftPlace = useCallback((entry: Element) => {
        leftPlace.current = EntryPlace(entry);
    }, []);
    useLayoutEffect(() => {
        if (leftPlace.current !== null) {
            FocusNear(tabs, leftPlace.current);
            leftPlace.current = null;
        }

        if (list.current !== null) {
            MoveDraggedTab(list.current, drag);
        }
    });
    useEffect(() => list.current === null ? undefined : WatchDrag(list.current, drag), [drag]);
    useEffect(() => list.current === null ? undefined : DropStrayClicks(list.current), []);
    return <div className="tab-strip" role="presentation" ref={strip} onContextMenu={properties.onContextMenu}
        onMouseDown={event => {
            LeaveFocusInPage(event);

            if (IsLeftPress(event) && event.target instanceof Element && event.target.closest("button") === null) {
                properties.OnEmptySpacePress(event.nativeEvent);
            }
        }}>
        <img className="app-icon" src={_iconAddress} alt="" draggable={false} />
        <div role="tablist" className="tab-list" aria-label={TextOf(texts, "TabListName")} ref={list}
            {...StripDragHandlers(drag)}>
            {ids.map(id => openIds.includes(id)
                ? <OpenTab key={id} Id={id} Tabs={tabs} Drag={drag} Texts={texts} OnFocusedLeave={noteLeftPlace} />
                : <UndoItem key={`Undo ${String(id)}`} ElementId={UndoElementId(id)}
                    Text={TextOf(texts, "UndoClosedTab")} OnFocusedLeave={noteLeftPlace}
                    OnRestore={isByPointer => {
                        tabs.Restore(id, isByPointer);
                    }} />)}
            <StripEntry IsSelected={false} OnFocusedLeave={noteLeftPlace}>
                <PlusButton Tabs={tabs} GameFiles={properties.GameFiles} Texts={texts} />
            </StripEntry>
        </div>
        <div role="group" aria-label={TextOf(texts, "TabListName")}
            aria-owns={[...buttonIds, PlusElementId].join(" ")} />
    </div>;
}