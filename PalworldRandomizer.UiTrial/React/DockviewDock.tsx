import { DockviewDefaultTab, DockviewReact, type DockviewApi, type IDockviewHeaderActionsProps,
    type IDockviewPanelHeaderProps, type IDockviewPanelProps } from "dockview-react";
import type { ReactNode } from "react";
import { DockviewMover, dockviewOptions, OpenDockview } from "../Shared/DockviewLayout.ts";
import type { PanelId } from "../Shared/Panels.ts";
import { PanelButtons } from "./Controls.tsx";
import { PanelContent } from "./PanelContent.tsx";

/** The content of a panel. */
function Panel({ api }: IDockviewPanelProps): ReactNode {
    return <PanelContent panel={api.id as PanelId} />;
}

/** The tab of a panel without a close button. */
function Tab(props: IDockviewPanelHeaderProps): ReactNode {
    return <DockviewDefaultTab {...props} hideClose />;
}

/** The buttons of the shown panel of a group. */
function Buttons({ activePanel, containerApi }: IDockviewHeaderActionsProps): ReactNode {
    return activePanel === undefined ? null
        : <PanelButtons panel={activePanel.id as PanelId} mover={DockviewMover(containerApi as DockviewApi)} />;
}

const _components = { panel: Panel };

/** The page docked by dockview. */
export function DockviewDock(): ReactNode {
    return <DockviewReact {...dockviewOptions} components={_components} defaultTabComponent={Tab}
        rightHeaderActionsComponent={Buttons} onReady={event => {
            OpenDockview(event.api);
        }} />;
}
