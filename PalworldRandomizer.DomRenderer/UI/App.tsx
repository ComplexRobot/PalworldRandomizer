import type { ReactNode } from "react";
import type { IUIHost } from "./Host/IUIHost.js";
import { PageArea } from "./Pages/PageArea.tsx";
import type { ITabCommands } from "./Tabs/ITabCommands.ts";
import { TabStrip } from "./Tabs/TabStrip.tsx";
import type { Texts } from "./Texts/Texts.ts";
import { TitleRow } from "./TitleRow/TitleRow.tsx";
import { WindowControls } from "./Window/WindowControls.tsx";

/** What the UI shows and does. */
interface IAppProperties {
    /** The host that shows the UI. */
    readonly Host: IUIHost;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The whole UI: its parts, each in its place in the window. */
export function App(properties: IAppProperties): ReactNode {
    const { Host: host, Tabs: tabs, Texts: texts } = properties;
    const frame = host.Window;
    return <div className="window" data-window-buttons={frame?.ButtonSide}>
        <TabStrip Tabs={tabs} Texts={texts} OnEmptySpaceDoubleClick={() => {
            frame?.ToggleMaximized();
        }} />
        <TitleRow BuildKind={host.BuildKind} Texts={texts} />
        <PageArea Tabs={tabs} Texts={texts} />
        <div className="status-bar" />
        {frame !== null && <WindowControls Window={frame} Texts={texts} />}
    </div>;
}