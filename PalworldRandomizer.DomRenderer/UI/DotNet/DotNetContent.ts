import type { DotNetFailure } from "../Host/DotNetFailure.js";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import { TextOf, type Texts, TextWith } from "../Texts/Texts.ts";
import type { IToastAction } from "../Toasts/IToastAction.ts";
import type { IToastContent } from "../Toasts/IToastContent.ts";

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

/**
 * What a toast says about the state of the installation, which the section on Setup shows too, or null when it says
 * nothing.
 */
export function DotNetContent(state: DotNetState, setup: IDotNetSetup): IToastContent | null {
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