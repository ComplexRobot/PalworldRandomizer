import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { IToastContent } from "../Toasts/IToastContent.ts";

/** The toast of the installation. */
interface ISetupToast {
    /** The number of the toast. */
    readonly Id: number;

    /** The kind of the state that it shows. */
    readonly Kind: DotNetState["Kind"];
}

/** What the toast says about the state of the installation. That of a failed one has a button that tries again. */
function ContentOf(state: DotNetState, setup: IDotNetSetup, texts: Texts): IToastContent {
    switch (state.Kind) {
        case "Installing":
            return {
                Title: TextOf(texts, "DotNetInstallingTitle"),
                Text: TextOf(texts, "DotNetInstallingText"),
                Important: false,
                Progress: state.Percent,
            };
        case "Installed":
            return {
                Title: TextOf(texts, "DotNetInstalledTitle"),
                Text: TextOf(texts, "DotNetInstalledText"),
                Important: false,
            };
        case "Failed":
            return {
                Title: TextOf(texts, "DotNetFailedTitle"),
                Text: TextOf(texts, `DotNet${state.Reason}Text`),
                Important: true,
                Action: {
                    Name: TextOf(texts, "DotNetRetryButtonName"),

                    /** Tries the installation again. */
                    Run() {
                        setup.Retry();
                    },
                },
            };
    }
}

/**
 * Shows the installation of .NET in one toast at a time. A new kind of state gets a new toast, so that the user sees it
 * also after closing the one before.
 */
export function ShowDotNetSetup(setup: IDotNetSetup, toasts: IToastCommands, texts: Texts): void {
    let shown: ISetupToast | null = null;
    setup.Watch(state => {
        const content = ContentOf(state, setup, texts);

        if (shown?.Kind === state.Kind) {
            toasts.Replace(shown.Id, content);
            return;
        }

        if (shown !== null) {
            toasts.Close(shown.Id);
        }

        shown = { Id: toasts.Show(content), Kind: state.Kind };
    });
}