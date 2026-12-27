import type { DotNetObstacle } from "../Host/DotNetObstacle.js";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import { NamedToasts } from "../Toasts/NamedToasts.ts";
import { DotNetContent } from "./DotNetContent.ts";
import { ShowMissingDotNet } from "./MissingDotNet.ts";

/** The name of the toast of the installation. */
const _name = "Setup";

/**
 * Shows the installation of .NET in one toast at a time. A new kind of state gets a new toast, so that the user sees it
 * also after closing the one before. Shows one toast that says why when .NET does not run.
 */
export function ShowDotNetSetup(setup: IDotNetSetup | DotNetObstacle, toasts: IToastCommands): void {
    if (typeof setup === "string") {
        ShowMissingDotNet(setup, toasts);
        return;
    }

    const shown = new NamedToasts<typeof _name>(toasts);
    let lastKind: DotNetState["Kind"] | null = null;
    setup.Watch(state => {
        const content = DotNetContent(state, setup);

        if (content === null) {
            shown.Close(_name);
        } else if (state.Kind === lastKind) {
            shown.Replace(_name, content);
        } else {
            shown.Show(_name, content);
        }

        lastKind = state.Kind;
    });
}