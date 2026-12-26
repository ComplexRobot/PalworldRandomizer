import type { DotNetFailure } from "../Host/DotNetFailure.js";
import type { DotNetObstacle } from "../Host/DotNetObstacle.js";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import { TextOf, type Texts, TextWith } from "../Texts/Texts.ts";
import type { IToastAction } from "../Toasts/IToastAction.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { IToastContent } from "../Toasts/IToastContent.ts";
import { ShowMissingDotNet } from "./MissingDotNet.ts";

/** The toast of the installation. */
interface ISetupToast {
    /** The number of the toast. */
    readonly Id: number;

    /** The kind of the state that it shows. */
    readonly Kind: DotNetState["Kind"];
}

/** Why the installation failed, and on a line of its own how to get .NET by hand. */
function FailureText(reason: DotNetFailure, setup: IDotNetSetup, texts: Texts): string {
    return `${TextOf(texts, `DotNet${reason}Text`)}\n${TextWith(texts, "DotNetByHandText", setup.DownloadPage)}`;
}

/** What the user can do after a failed installation: try again, or get .NET from Microsoft's page by hand. */
function WaysOut(setup: IDotNetSetup): readonly IToastAction[] {
    return [{
        Name: texts => TextOf(texts, "DotNetRetryButtonName"),

        /** Tries again, and first looks for a .NET that the user installed by hand. */
        Run() {
            setup.Retry();
        },
    }, {
        Name: texts => TextOf(texts, "DotNetDownloadPageButtonName"),

        /** Opens the page. */
        Run() {
            setup.OpenDownloadPage();
        },
    }];
}

/** What the toast says about the state of the installation, or null when none shows. */
function ContentOf(state: DotNetState, setup: IDotNetSetup): IToastContent | null {
    switch (state.Kind) {
        case "Installing":
            return {
                Title: texts => TextOf(texts, "DotNetInstallingTitle"),
                Text: texts => TextOf(texts, "DotNetInstallingText"),
                Important: false,
                Progress: state.Percent,
            };
        case "Installed":
            return {
                Title: texts => TextOf(texts, "DotNetInstalledTitle"),
                Text: texts => TextOf(texts, "DotNetInstalledText"),
                Important: false,
            };
        case "Failed":
            return {
                Title: texts => TextOf(texts, "DotNetFailedTitle"),
                Text: texts => FailureText(state.Reason, setup, texts),
                Important: true,
                StaysOpen: true,
                Actions: WaysOut(setup),
            };
        case "ProgramFailed":
            return null;
    }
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
        const content = ContentOf(state, setup);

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