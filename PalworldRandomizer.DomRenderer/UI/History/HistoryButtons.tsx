import type { ReactNode } from "react";
import { useStore } from "zustand";
import { SymbolText } from "../Shared/SymbolText.tsx";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { CanGoBack, CanGoForward, GoBack, GoForward } from "./HistoryRules.ts";

/** What the back and forward buttons act on. */
interface IHistoryButtonsProperties {
    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The back and forward buttons of the page of the selected tab, which show once its history holds a second entry. */
export function HistoryButtons(properties: IHistoryButtonsProperties): ReactNode {
    const { Tabs: tabs, Texts: texts } = properties;
    const { Id: id, Page: page } = SelectedTab(useStore(tabs.State));
    const canGoBack = CanGoBack(page.History);
    const canGoForward = CanGoForward(page.History);
    return (canGoBack || canGoForward) && <div className="history-buttons">
        <button type="button" className="history-button" aria-label={TextOf(texts, "BackButtonName")}
            disabled={!canGoBack} onClick={() => {
                tabs.ChangeHistory(id, GoBack);
            }}>
            <SymbolText Name="ArrowLeft" />
        </button>
        <button type="button" className="history-button" aria-label={TextOf(texts, "ForwardButtonName")}
            disabled={!canGoForward} onClick={() => {
                tabs.ChangeHistory(id, GoForward);
            }}>
            <SymbolText Name="ArrowRight" />
        </button>
    </div>;
}