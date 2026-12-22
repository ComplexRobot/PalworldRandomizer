import { themeDark, type DockviewApi, type DockviewDndStrategy, type DockviewGroupPanel,
    type SerializedDockview } from "dockview-core";
import { FocusTab, NearerSide, panelTitles, SavedLayout, SaveLayout, type IPanelMover, type PanelId }
    from "./Panels.ts";

const _library = "dockview";

/** The word of dockview for each side of the page. */
const _directions = { left: "left", right: "right", top: "above", bottom: "below" } as const;

/** The options of dockview: the pointer mode, or the browser's own drag when the address asks for it. */
export const dockviewOptions = {
    dndStrategy: (new URLSearchParams(window.location.search).get("drag") ?? "pointer") as DockviewDndStrategy,
    theme: themeDark,
    disableFloatingGroups: true,

    // The zone at each edge of the page reaches past the strip there, which is 35 pixels wide.
    dndEdges: { activationSize: { type: "pixels" as const, value: 50 }, size: { type: "percentage" as const,
        value: 25 } },
};

/** Opens the strip of the tab that Enter or Space activates, which dockview does only for a click. */
function OpenStripByKey(event: KeyboardEvent, api: DockviewApi): void {
    const isTab = event.target instanceof Element && event.target.matches('[role="tab"]');
    const group = api.activePanel?.group.api;

    if (isTab && (event.key === "Enter" || event.key === " ") && group?.location.type === "edge"
        && group.isCollapsed()) {
        group.expand();
    }
}

/** Fills dockview with the saved layout or the first one, and saves each change. */
export function OpenDockview(api: DockviewApi): void {
    const saved = SavedLayout(_library);

    if (saved === null) {
        FillDockview(api);
    } else {
        api.fromJSON(saved as SerializedDockview);
    }

    document.addEventListener("keydown", event => {
        OpenStripByKey(event, api);
    });
    api.onDidLayoutChange(() => {
        SaveLayout(_library, api.toJSON());
    });
}

/** Adds the panels where the page first shows them. */
function FillDockview(api: DockviewApi): void {
    /** Adds the panel on the side of the other one with the size. */
    function Add(id: PanelId, referencePanel: PanelId, direction: "right" | "below", size: object): void {
        api.addPanel({ id, component: "panel", title: panelTitles[id], position: { referencePanel, direction },
            ...size });
    }

    api.addPanel({ id: "areas", component: "panel", title: panelTitles.areas });
    Add("editor", "areas", "right", { initialWidth: 640 });
    Add("status", "editor", "below", { initialHeight: 200 });
    Add("controls", "status", "right", {});
    Strip(api, "right");
    api.addPanel({ id: "results", component: "panel", title: panelTitles.results, inactive: true,
        position: { referenceGroup: "strip-right" } });
}

/** Makes the strip at the side when it is missing. */
function Strip(api: DockviewApi, side: "left" | "right"): void {
    if (api.getEdgeGroup(side) === undefined) {
        api.addEdgeGroup(side, { id: `strip-${side}`, initialSize: 280, collapsed: true });
    }
}

/** Removes each strip without a panel. */
function RemoveEmptyStrips(api: DockviewApi): void {
    for (const side of ["left", "right"] as const) {
        const strip = api.getEdgeGroup(side);
        const group = strip === undefined ? undefined : api.getGroup(strip.id);

        if (group?.panels.length === 0) {
            api.removeEdgeGroup(side);
        }
    }
}

/** Moves the panels of dockview. */
export function DockviewMover(api: DockviewApi): IPanelMover {
    return {
        Dock(panel, side) {
            const group = api.addGroup({ direction: _directions[side] });
            api.getPanel(panel)?.api.moveTo({ group });
            RemoveEmptyStrips(api);
            FocusTab(panel);
        },
        Hide(panel) {
            const side = NearerSide(document.querySelector(`[data-panel="${panel}"]`));
            Strip(api, side);
            const strip = api.getEdgeGroup(side);
            const group = strip === undefined ? undefined : api.getGroup(strip.id);

            if (group !== undefined) {
                api.getPanel(panel)?.api.moveTo({ group: group as DockviewGroupPanel });
                strip?.collapse();
                FocusTab(panel);
            }
        },
    };
}
