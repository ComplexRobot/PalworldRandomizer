import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { IUIHost } from "../Host/IUIHost.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { PageStorage } from "./PageStorage.ts";
import { ReadSettings } from "./SavedSettings.ts";
import { SettingsCommands } from "./SettingsCommands.ts";
import { IsBlocked, SettingsMessage } from "./SettingsMessage.ts";
import { SettingsName } from "./SettingsName.ts";

/**
 * Reads the settings from the place that the host names. The host logs each error of that place, and a toast tells the
 * user when a setting could not be read, unless the message about a blocked .NET covers it, or could not be saved.
 */
export async function StartSettings(host: IUIHost, toasts: IToastCommands,
    languages: readonly ILanguage[]): Promise<ISettingsCommands> {
    const storage = host.Settings ?? PageStorage(window, SettingsName);
    const unread: unknown[] = [];

    /** Hands the host the text of the error. */
    function LogError(error: unknown): void {
        host.ReportError(ErrorText(error));
    }

    const settings = await ReadSettings(storage, languages, error => unread.push(error));
    unread.forEach(LogError);

    if (unread.some(error => !IsBlocked(host, error))) {
        toasts.Show(SettingsMessage("UnreadableSettingsTitle", "UnreadableSettingsText", SettingsName));
    }

    return new SettingsCommands(settings, storage, languages, error => {
        LogError(error);
        toasts.Show(SettingsMessage("UnsavedSettingsTitle", "UnsavedSettingsText", SettingsName));
    });
}