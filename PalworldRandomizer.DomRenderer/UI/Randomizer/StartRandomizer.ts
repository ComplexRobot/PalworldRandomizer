import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { IUIHost } from "../Host/IUIHost.js";
import { PageStorage } from "../Settings/PageStorage.ts";
import { IsBlocked, SettingsMessage } from "../Settings/SettingsMessage.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import { NamedToasts } from "../Toasts/NamedToasts.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import { RandomizerCommands } from "./RandomizerCommands.ts";
import { RandomizerSettingsName } from "./RandomizerFiles.ts";
import { ReadRandomizer } from "./ReadRandomizer.ts";

/**
 * Reads the settings of the randomizer from the places that the host names. The host logs each error of these places. A
 * toast tells the user which values the page shows when some could not be read, unless the message about a blocked .NET
 * covers it, and when a change could not be saved. That one closes once a later change is saved, which saves all.
 */
export async function StartRandomizer(host: IUIHost, toasts: IToastCommands,
    rules: IRandomizerRules): Promise<IRandomizerCommands> {
    const storage = host.RandomizerSettings ?? PageStorage(window, RandomizerSettingsName);
    const unsaved = new NamedToasts<"Unsaved">(toasts);
    const state = await ReadRandomizer(rules, storage, host.ReleasedSettings, (error, textName, fileName) => {
        host.ReportError(ErrorText(error));

        if (!IsBlocked(host, error)) {
            toasts.Show(SettingsMessage("UnreadableSettingsTitle", textName, fileName));
        }
    });
    return new RandomizerCommands(state, storage, rules, {
        /** Logs the error and shows the message. */
        Fail(error) {
            host.ReportError(ErrorText(error));
            unsaved.Show("Unsaved",
                SettingsMessage("UnsavedSettingsTitle", "UnsavedRandomizerText", RandomizerSettingsName));
        },

        /** Closes the message. */
        Succeed() {
            unsaved.Close("Unsaved");
        },
    });
}