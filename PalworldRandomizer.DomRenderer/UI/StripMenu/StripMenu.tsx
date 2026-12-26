import { type ReactNode, useEffect, useState } from "react";
import { useStore } from "zustand";
import type { IHostWindow } from "../Host/IHostWindow.js";
import { ContextMenu } from "../PopUps/ContextMenu.tsx";
import { IsMac } from "../Shared/System.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IStripMenuTarget } from "./IStripMenuTarget.ts";
import { HintsOf, TabRows, WindowRows } from "./StripMenuRows.ts";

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

/** The context menu of a tab, an Undo item, the plus or the empty space of the strip, which also acts on the window. */
export function StripMenu(properties: IStripMenuProperties): ReactNode {
    const { Target: target, Tabs: tabs, Window: frame, Texts: texts } = properties;
    const state = useStore(tabs.State);
    const [isMaximized, setIsMaximized] = useState(false);
    useEffect(() => frame?.WatchMaximized(setIsMaximized), [frame]);
    const tabRows = TabRows(tabs, state, target.TabId, texts, HintsOf(frame, IsMac(), texts));
    const windowRows = target.Entry === null ? WindowRows(frame, isMaximized, texts) : [];
    return <ContextMenu Name={TextOf(texts, "StripMenuName")} Place={target.Place} Owner={target.Entry}
        Rows={[...tabRows, ...windowRows]} OnClose={properties.OnClose} />;
}