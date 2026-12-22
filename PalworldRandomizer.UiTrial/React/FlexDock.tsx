import { Actions, BorderNode, DockLocation, Layout, Model, TabNode, TabSetNode, type IJsonModel }
    from "flexlayout-react";
import { useState, type ReactNode } from "react";
import { FocusTab, NearerSide, panelTitles, SavedLayout, SaveLayout, type IPanelMover, type PanelId, type Side }
    from "../Shared/Panels.ts";
import { PanelButtons } from "./Controls.tsx";
import { PanelContent } from "./PanelContent.tsx";

const _library = "flex";
const _locations: Readonly<Record<Side, DockLocation>> = {
    left: DockLocation.LEFT, right: DockLocation.RIGHT, top: DockLocation.TOP, bottom: DockLocation.BOTTOM,
};

/** The description of the panel as a tab. */
function Tab(panel: PanelId): object {
    return { type: "tab", id: panel, name: panelTitles[panel], component: panel };
}

const _first: IJsonModel = {
    global: { tabEnableClose: false, tabEnableRename: false, tabSetEnableMaximize: false, tabSetEnableTabWrap: true,
        borderEnableAutoHide: true, borderSize: 280 },
    borders: [
        { type: "border", location: "left", borderType: "overlay", children: [] },
        { type: "border", location: "right", borderType: "overlay", children: [Tab("results")] },
    ],
    layout: { type: "row", children: [
        { type: "tabset", weight: 34, children: [Tab("areas")] },
        { type: "row", weight: 66, children: [
            { type: "tabset", weight: 66, children: [Tab("editor")] },
            { type: "row", weight: 34, children: [
                { type: "tabset", children: [Tab("status")] },
                { type: "tabset", children: [Tab("controls")] },
            ] },
        ] },
    ] },
};

/** The page docked by FlexLayout. */
export function FlexDock(): ReactNode {
    const [model] = useState(() => Model.fromJson(SavedLayout(_library) as IJsonModel | null ?? _first));
    const mover: IPanelMover = {
        Dock(panel, side) {
            model.doAction(Actions.moveNode(panel, model.getRootRow()?.getId() ?? "", _locations[side], -1, true));
            FocusTab(panel);
        },
        Hide(panel) {
            const side = NearerSide(document.querySelector(`[data-panel="${panel}"]`));
            let border = "";
            model.visitNodes(node => {
                if (node instanceof BorderNode && node.getLocation() === _locations[side]) {
                    border = node.getId();
                }
            });
            model.doAction(Actions.moveNode(panel, border, DockLocation.CENTER, -1, false));
            FocusTab(panel);
        },
    };
    return <Layout model={model} realtimeResize
        factory={node => <PanelContent panel={node.getId() as PanelId} />}
        keyMap={{ focusTabToggle: "F6", focusNextTabset: "Ctrl+]", focusPreviousTabset: "Ctrl+[" }}
        onModelChange={() => {
            SaveLayout(_library, model.toJson());
        }}
        onRenderTabSet={(node, values) => {
            const tab = node instanceof TabSetNode || node instanceof BorderNode ? node.getSelectedNode() : undefined;

            if (tab instanceof TabNode) {
                values.buttons.push(<PanelButtons key="buttons" panel={tab.getId() as PanelId} mover={mover} />);
            }
        }} />;
}
