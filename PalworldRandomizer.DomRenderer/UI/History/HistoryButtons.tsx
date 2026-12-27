import { type ReactNode, useId } from "react";
import { useStore } from "zustand";
import type { IPopUpRow } from "../PopUps/IPopUpRow.ts";
import { PopUpList } from "../PopUps/PopUpList.tsx";
import { OpensOnRightClick } from "../PopUps/PopUpOpeners.ts";
import { type SymbolName, SymbolText } from "../Shared/SymbolText.tsx";
import { ShownPages } from "../Tabs/DockedTabs.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { EntryTitle } from "./EntryTitle.ts";
import type { HistoryChange } from "./HistoryChange.ts";
import { CanGoBack, CanGoForward, GoBack, GoForward, GoTo, HasOtherEntry } from "./HistoryRules.ts";
import type { IHistoryEntry } from "./IHistoryEntry.ts";

/** What the back and forward buttons act on. */
interface IHistoryButtonsProperties {
    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What the button of one way through a history shows and does. */
interface IHistoryButtonProperties {
    /** The accessible name of the button and of its list. */
    readonly Name: string;

    /** The name of the symbol of the button. */
    readonly Symbol: SymbolName;

    /** Whether an entry lies that way. */
    readonly IsEnabled: boolean;

    /** The entries that way, nearest first. */
    readonly Entries: readonly IHistoryEntry[];

    /** The title of the entry in the list. */
    readonly TitleOf: (entry: IHistoryEntry) => string;

    /** The change that goes one entry that way. */
    readonly Step: HistoryChange;

    /** Makes the change to the history. */
    readonly OnChange: (change: HistoryChange) => void;
}

/**
 * The button of one way through a history. A click goes one entry that way, and a right-click lists the entries. A
 * button without an entry that way is only dimmed, because a disabled one loses the focus.
 */
function HistoryButton(properties: IHistoryButtonProperties): ReactNode {
    const { Name: name, OnChange: onChange } = properties;
    const listId = useId();
    const rows = properties.Entries.map((entry, place): IPopUpRow => ({
        Key: place,
        Content: properties.TitleOf(entry),

        /** Goes to the entry. */
        OnPick() {
            onChange(history => GoTo(history, entry));
        },
    }));
    const opener = OpensOnRightClick(listId, () => {
        onChange(properties.Step);
    });
    return <PopUpList Id={listId} Name={name} Alignment="Left" Rows={rows}>
        <button type="button" className="flat-button history-button" aria-label={name}
            aria-disabled={!properties.IsEnabled} {...opener}>
            <SymbolText Name={properties.Symbol} />
        </button>
    </PopUpList>;
}

/**
 * The back and forward buttons of the page of the selected tab. They show once the history of the page in the middle or
 * of a docked one holds a second entry, so that the pages stay where they are when a press brings another one into use.
 * A window too small for all these pages shows them for one without room too. If they went away there, their room could
 * be enough for all pages, which would bring them back, and so on without end.
 */
export function HistoryButtons(properties: IHistoryButtonsProperties): ReactNode {
    const { Tabs: tabs, Texts: texts } = properties;
    const id = useStore(tabs.State, state => state.SelectedId);
    const page = useStore(tabs.State, state => SelectedTab(state).Page);
    const isShown = useStore(tabs.State, state => ShownPages(state).some(shown => HasOtherEntry(shown.History)));
    const canGoBack = CanGoBack(page.History);
    const canGoForward = CanGoForward(page.History);
    const shared: Pick<IHistoryButtonProperties, "TitleOf" | "OnChange"> = {
        TitleOf: entry => EntryTitle(entry, page.Name, texts),

        /** Makes the change to the history of the selected tab. */
        OnChange(change) {
            tabs.ChangeHistory(id, change);
        },
    };
    return isShown && <div className="history-buttons">
        <HistoryButton Name={TextOf(texts, "BackButtonName")} Symbol="ArrowLeft" IsEnabled={canGoBack}
            Entries={page.History.Behind} Step={GoBack} {...shared} />
        <HistoryButton Name={TextOf(texts, "ForwardButtonName")} Symbol="ArrowRight" IsEnabled={canGoForward}
            Entries={page.History.Ahead} Step={GoForward} {...shared} />
    </div>;
}