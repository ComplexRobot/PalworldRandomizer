import { type ReactNode, useEffect, useState } from "react";
import { useStore } from "zustand";
import type { IHostWindow } from "../Host/IHostWindow.js";
import { ClosePopUps } from "../PopUps/ClosePopUps.ts";
import { ContextMenu } from "../PopUps/ContextMenu.tsx";
import { IsMac } from "../Shared/System.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IStripMenuTarget } from "./IStripMenuTarget.ts";
import { HintsOf, TabRows, WindowRows } from "./StripMenuRows.ts";
import { LosesEntry } from "./StripMenuTarget.ts";

/** What a context menu of the tab strip shows and acts on. */
interface IStripMenuProperties {
    /** What the menu acts on and where it opens. */
    readonly Target: IStripMenuTarget;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The window, or null in a browser. */
    readonly Window: IHostWindow | null;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes the menu out of the page. */
    readonly OnClose: () => void;
}

/**
 * The context menu of a tab, an Undo item, the plus or the empty space of the strip, which also acts on the window. It
 * closes right before its tab or its Undo item leaves the strip, so that the strip takes care of a focus that goes back
 * there.
 */
export function StripMenu(properties: IStripMenuProperties): ReactNode {
    const { Target: target, Tabs: tabs, Window: frame, Texts: texts } = properties;
    const state = useStore(tabs.State);
    const [isMaximized, setIsMaximized] = useState(false);
    useEffect(() => frame?.WatchMaximized(setIsMaximized), [frame]);
    useEffect(() => tabs.State.subscribe((after, before) => {
        if (LosesEntry(target, before, after)) {
            ClosePopUps();
        }
    }), [tabs, target]);
    const tabRows = TabRows(tabs, state, target.TabId, texts, HintsOf(frame, IsMac(), texts));
    const windowRows = target.Entry === null ? WindowRows(frame, isMaximized, texts) : [];
    return <ContextMenu Name={TextOf(texts, "StripMenuName")} Point={target.Point} Owner={target.Entry}
        Rows={[...tabRows, ...windowRows]} OnClose={properties.OnClose} />;
}