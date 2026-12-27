import type { DotNetObstacle } from "../Host/DotNetObstacle.js";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import { DotNetContent } from "./DotNetContent.ts";
import { ShowMissingDotNet } from "./MissingDotNet.ts";

/** The toast of the installation. */
interface ISetupToast {
    /** The number of the toast. */
    readonly Id: number;

    /** The kind of the state that it shows. */
    readonly Kind: DotNetState["Kind"];
}

/**
 * Shows the installation of .NET in one toast at a time. A new kind of state gets a new toast, so that the user sees it
 * also after closing the one before. Shows one toast that says why when .NET does not run.
 */
export function ShowDotNetSetup(setup: IDotNetSetup | DotNetObstacle, toasts: IToastCommands): void {
    if (typeof setup === "string") {
        ShowMissingDotNet(setup, toasts);
        return;
    }

    let shown: ISetupToast | null = null;
    setup.Watch(state => {
        const content = DotNetContent(state, setup);

        if (shown?.Kind === state.Kind && content !== null) {
            toasts.Replace(shown.Id, content);
            return;
        }

        if (shown !== null) {
            toasts.Close(shown.Id);
        }

        shown = content === null ? null : { Id: toasts.Show(content), Kind: state.Kind };
    });
}