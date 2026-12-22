import type { PanelId } from "../Shared/Panels.ts";
import { OpenEditor } from "../Shared/SpawnEditor.ts";
import { Controls } from "./Controls.ts";
import { Make } from "./General/Make.ts";
import type { Scope } from "./General/Scope.ts";
import { SpawnTree } from "./SpawnTree.ts";

/** What the panel holds, until the scope closes. */
export function PanelContent(scope: Scope, panel: PanelId): HTMLElement {
    return Make("section", "panel", { "data-panel": panel }, Content(scope, panel));
}

/** The content of the panel. */
function Content(scope: Scope, panel: PanelId): HTMLElement {
    switch (panel) {
        case "areas": return SpawnTree(scope);
        case "editor": return Editor(scope);
        case "controls": return Controls(scope);
        case "status": return Make("div", "note", {}, Make("strong", "", {}, "Generating spawn tables"),
            Make("progress", "", { "value": "46", "max": "100", "aria-label": "Generation" }),
            Make("span", "", {}, "Elapsed 00:12, ETA 00:14"));
        case "results": return Make("p", "note", {}, "4 templates applied, 6 areas changed.");
    }
}

/** The text editor, which lives as long as the panel. */
function Editor(scope: Scope): HTMLElement {
    const parent = Make("div", "editor");
    const view = OpenEditor(parent);
    scope.Add(() => {
        view.destroy();
    });
    return parent;
}
