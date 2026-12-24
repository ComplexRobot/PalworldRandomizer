import { type ReactNode, useEffect, useState } from "react";
import { HistoryButtons } from "./History/HistoryButtons.tsx";
import type { IUIHost } from "./Host/IUIHost.js";
import type { ILicensesCommands } from "./Licenses/ILicensesCommands.ts";
import { PageArea } from "./Pages/PageArea.tsx";
import { DrawingGuard } from "./Shared/DrawingGuard.tsx";
import type { ITabCommands } from "./Tabs/ITabCommands.ts";
import { TabStrip } from "./Tabs/TabStrip.tsx";
import { TextOf, type Texts } from "./Texts/Texts.ts";
import type { IToastCommands } from "./Toasts/IToastCommands.ts";
import { ToastStack } from "./Toasts/ToastStack.tsx";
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

    /** The licenses of everything of others that the app ships. */
    readonly Licenses: ILicensesCommands;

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
    const [isFullScreen, setIsFullScreen] = useState(false);
    useEffect(() => frame?.WatchFullScreen(setIsFullScreen), [frame]);
    return <div className="window" data-window-buttons={frame?.Buttons} data-full-screen={isFullScreen}>
        <WindowTitle Title={TextOf(texts, "WindowTitle")} Window={frame} />
        <DrawingGuard Texts={texts} AdviceName="FailedWindowText" ErrorLog={host}>
            <TabStrip Tabs={tabs} Texts={texts} OnEmptySpaceDoubleClick={() => {
                frame?.ToggleMaximized();
            }} />
            {properties.children}
            <div className="content">
                <HistoryButtons Tabs={tabs} Texts={texts} />
                <PageArea Tabs={tabs} Licenses={properties.Licenses} Texts={texts} ErrorLog={host} />
                <ToastStack Toasts={properties.Toasts} Texts={texts} />
            </div>
            <div className="status-bar" />
        </DrawingGuard>
        {frame !== null && <WindowControls Window={frame} Texts={texts} />}
    </div>;
}