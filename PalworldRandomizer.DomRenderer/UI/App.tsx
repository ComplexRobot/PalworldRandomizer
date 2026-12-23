import type { ReactNode } from "react";
import { HistoryButtons } from "./History/HistoryButtons.tsx";
import type { IUIHost } from "./Host/IUIHost.js";
import { PageArea } from "./Pages/PageArea.tsx";
import type { ITabCommands } from "./Tabs/ITabCommands.ts";
import { TabStrip } from "./Tabs/TabStrip.tsx";
import { TextOf, type Texts } from "./Texts/Texts.ts";
import { TitleRow } from "./TitleRow/TitleRow.tsx";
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

    /** The version of the app. */
    readonly Version: string;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The toasts of the window. */
    readonly Toasts: IToastCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The whole UI: its parts, each in its place in the window. */
export function App(properties: IAppProperties): ReactNode {
    const { Host: host, Tabs: tabs, Texts: texts } = properties;
    const frame = host.Window;
    return <div className="window" data-window-buttons={frame?.ButtonSide}>
        <WindowTitle Title={TextOf(texts, "WindowTitle")} Window={frame} />
        <TabStrip Tabs={tabs} Texts={texts} OnEmptySpaceDoubleClick={() => {
            frame?.ToggleMaximized();
        }} />
        {properties.children}
        <TitleRow Tabs={tabs} Version={properties.Version} BuildKind={host.BuildKind} Texts={texts} />
        <div className="content">
            <HistoryButtons Tabs={tabs} Texts={texts} />
            <PageArea Tabs={tabs} Texts={texts} />
            <ToastStack Toasts={properties.Toasts} Texts={texts} />
        </div>
        <div className="status-bar" />
        {frame !== null && <WindowControls Window={frame} Texts={texts} />}
    </div>;
}