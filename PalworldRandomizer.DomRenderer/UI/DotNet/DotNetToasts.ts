import type { DotNetFailure } from "../Host/DotNetFailure.js";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import { type LanguageTexts, TextsIn } from "../Languages/LanguageRules.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IToastAction } from "../Toasts/IToastAction.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { IToastContent } from "../Toasts/IToastContent.ts";

/** The toast of the installation. */
interface ISetupToast {
    /** The number of the toast. */
    readonly Id: number;

    /** The state that it shows. */
    readonly State: DotNetState;
}

/** Why the installation failed, and on a line of its own how to get .NET by hand. */
function FailureText(reason: DotNetFailure, setup: IDotNetSetup, texts: Texts): string {
    const byHand = TextOf(texts, "DotNetByHandText").replace("{0}", setup.DownloadPage);
    return `${TextOf(texts, `DotNet${reason}Text`)}\n${byHand}`;
}

/** What the user can do after a failed installation: try again, or get .NET from Microsoft's page by hand. */
function WaysOut(setup: IDotNetSetup, texts: Texts): readonly IToastAction[] {
    return [{
        Name: TextOf(texts, "DotNetRetryButtonName"),

        /** Tries again, and first looks for a .NET that the user installed by hand. */
        Run() {
            setup.Retry();
        },
    }, {
        Name: TextOf(texts, "DotNetDownloadPageButtonName"),

        /** Opens the page. */
        Run() {
            setup.OpenDownloadPage();
        },
    }];
}

/** What the toast says about the state of the installation. */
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
                Text: FailureText(state.Reason, setup, texts),
                Important: true,
                Actions: WaysOut(setup, texts),
            };
    }
}

/**
 * Shows the installation of .NET in one toast at a time, in the language of the settings, also after the user chooses
 * another one. A new kind of state gets a new toast, so that the user sees it also after closing the one before.
 */
export function ShowDotNetSetup(setup: IDotNetSetup, toasts: IToastCommands, settings: ISettingsCommands,
    languageTexts: LanguageTexts): void {
    let shown: ISetupToast | null = null;

    /** What the toast says about the state in the chosen language. */
    function Content(state: DotNetState): IToastContent {
        return ContentOf(state, setup, TextsIn(languageTexts, settings.State.getState().Language));
    }

    setup.Watch(state => {
        if (shown?.State.Kind === state.Kind) {
            shown = { Id: shown.Id, State: state };
            toasts.Replace(shown.Id, Content(state));
            return;
        }

        if (shown !== null) {
            toasts.Close(shown.Id);
        }

        shown = { Id: toasts.Show(Content(state)), State: state };
    });
    settings.State.subscribe(() => {
        if (shown !== null) {
            toasts.Replace(shown.Id, Content(shown.State));
        }
    });
}