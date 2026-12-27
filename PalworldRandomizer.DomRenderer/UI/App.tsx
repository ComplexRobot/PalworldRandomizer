import { type MouseEvent, type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { HistoryButtons } from "./History/HistoryButtons.tsx";
import type { IUIHost } from "./Host/IUIHost.js";
import type { IPageServices } from "./Pages/IPageServices.ts";
import { PageArea } from "./Pages/PageArea.tsx";
import { DrawingGuard } from "./Shared/DrawingGuard.tsx";
import type { IStripMenuTarget } from "./StripMenu/IStripMenuTarget.ts";
import { StripMenu } from "./StripMenu/StripMenu.tsx";
import { StripMenuTarget } from "./StripMenu/StripMenuTarget.ts";
import type { ITabCommands } from "./Tabs/ITabCommands.ts";
import { TabDrag } from "./Tabs/TabDrag.ts";
import { TabDropArea } from "./Tabs/TabDropArea.tsx";
import { TabStrip } from "./Tabs/TabStrip.tsx";
import { TextOf, type Texts } from "./Texts/Texts.ts";
import type { IToastCommands } from "./Toasts/IToastCommands.ts";
import { ToastStack } from "./Toasts/ToastStack.tsx";
import { NoteScrolling } from "./Window/NoteScrolling.ts";
import { WindowControls } from "./Window/WindowControls.tsx";
import { WindowTitle } from "./Window/WindowTitle.tsx";

/** What the UI shows and does. */
interface IAppProperties {
    /** The controls at the end of the tab strip. */
    readonly children?: ReactNode;

    /** The host that shows the UI. */
    readonly Host: IUIHost;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** What the pages of all tabs show and change together. */
    readonly Services: IPageServices;

    /** The toasts of the window. */
    readonly Toasts: IToastCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/**
 * The whole UI: its parts, each in its place in the window. The title and the buttons of the window stay when another
 * part cannot be drawn.
 */
export function App(properties: IAppProperties): ReactNode {
    const { Host: host, Tabs: tabs, Texts: texts } = properties;
    const frame = host.Window;
    const owner = useRef<HTMLDivElement>(null);
    const strip = useRef<HTMLDivElement>(null);
    const drag = useMemo(() => new TabDrag(tabs), [tabs]);
    const [isFullScreen, setIsFullScreen] = useState(false);
    const [menuTarget, setMenuTarget] = useState<IStripMenuTarget | null>(null);

    /** Opens the menu of what the strip shows there in the place of that of the browser. */
    function OpenStripMenu(event: MouseEvent): void {
        event.preventDefault();
        setMenuTarget(StripMenuTarget(event, tabs.State.getState()));
    }

    useEffect(() => frame?.WatchFullScreen(setIsFullScreen), [frame]);
    useEffect(() => owner.current === null || strip.current === null
        ? undefined : NoteScrolling(owner.current, strip.current), []);
    return <div className="window" data-window-buttons={frame?.Buttons} data-full-screen={isFullScreen} ref={owner}>
        <WindowTitle Title={TextOf(texts, "WindowTitle")} Window={frame} />
        <DrawingGuard Texts={texts} AdviceName="FailedWindowText" ErrorLog={host}>
            <TabStrip Tabs={tabs} GameFiles={properties.Services.GameFiles} Drag={drag} Texts={texts} ref={strip}
                onContextMenu={OpenStripMenu} OnEmptySpacePress={press => {
                    frame?.StartMove(press);
                }} />
            {menuTarget !== null && <StripMenu Target={menuTarget} Tabs={tabs} Window={frame} Texts={texts}
                OnClose={() => {
                    setMenuTarget(null);
                }} />}
            {properties.children}
            <div className="content">
                <HistoryButtons Tabs={tabs} Texts={texts} />
                <PageArea Tabs={tabs} Services={properties.Services} Texts={texts} ErrorLog={host}>
                    <TabDropArea Tabs={tabs} Target={drag.Target} />
                </PageArea>
            </div>
            <ToastStack Toasts={properties.Toasts} Texts={texts} />
            <div className="status-bar" />
        </DrawingGuard>
        {frame !== null && <WindowControls Window={frame} Texts={texts} onContextMenu={OpenStripMenu} />}
    </div>;
}