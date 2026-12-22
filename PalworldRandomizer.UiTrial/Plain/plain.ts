import { createDockview, type DockviewGroupPanel, type IDockviewPanel } from "dockview-core";
import { DockviewMover, dockviewOptions, OpenDockview } from "../Shared/DockviewLayout.ts";
import type { PanelId } from "../Shared/Panels.ts";
import { Mark, StartProbe, WaitForUse } from "../Shared/Probe.ts";
import { PanelButtons } from "./Controls.ts";
import { Make } from "./General/Make.ts";
import { Scope } from "./General/Scope.ts";
import { PanelContent } from "./PanelContent.ts";

/** The buttons in the header of a group, made again when another panel of the group is shown. */
class GroupButtons {
    /** The element in the header. */
    public readonly element = Make("div", "tools");

    /** What the buttons of the shown panel undo. */
    private _scope = new Scope();

    /** What the header undoes. */
    private readonly _outer = new Scope();

    /** Follows the shown panel of the group. */
    public constructor(group: DockviewGroupPanel) {
        const change = group.api.onDidActivePanelChange(() => {
            this.Show(group.activePanel);
        });
        this._outer.Add(() => {
            change.dispose();
        });
        this.Show(group.activePanel);
    }

    /** Dockview: the element is complete. */
    public init(): void {
        // The constructor filled the element.
    }

    /** Dockview: ends the buttons. */
    public dispose(): void {
        this._scope.Close();
        this._outer.Close();
    }

    /** Shows the buttons of the panel. */
    private Show(panel: IDockviewPanel | undefined): void {
        this._scope.Close();
        this._scope = new Scope();
        this.element.replaceChildren(...panel === undefined ? []
            : PanelButtons(this._scope, panel.id as PanelId, DockviewMover(dock)));
    }
}

const main = Make("main", "", { "data-dock": "" });
StartProbe();
document.getElementById("root")?.append(Make("header", "title-row", {}, Make("h1", "", {}, "Pal Spawn Editor"),
    Make("span", "", {}, "3.0 trial")), main);
const dock = createDockview(main, {
    ...dockviewOptions,
    createComponent: options => {
        const scope = new Scope();
        return {
            element: PanelContent(scope, options.id as PanelId),
            init(): void {
                // The element is complete.
            },
            dispose(): void {
                scope.Close();
            },
        };
    },
    createTabComponent: () => {
        const element = Make("div", "dv-default-tab");
        return {
            element,
            init(parameters): void {
                element.append(Make("div", "dv-default-tab-content", {}, parameters.title));
            },
        };
    },
    defaultTabComponent: "title",
    createRightHeaderActionComponent: group => new GroupButtons(group),
});
OpenDockview(dock);
Mark("rendered");
WaitForUse();
