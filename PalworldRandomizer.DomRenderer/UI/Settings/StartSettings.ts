import { ErrorText } from "../../Renderer/ErrorText.ts";
import { IsSecurityError } from "../../Renderer/IsSecurityError.ts";
import type { IUIHost } from "../Host/IUIHost.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
import { TextOf, TextWith } from "../Texts/Texts.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { PageStorage } from "./PageStorage.ts";
import { ReadSettings } from "./SavedSettings.ts";
import { SettingsCommands } from "./SettingsCommands.ts";
import { SettingsName } from "./SettingsName.ts";

/** Shows a toast with the title and the text about the settings, which stays until the user closes it. */
function ShowMessage(toasts: IToastCommands, titleName: string, textName: string): void {
    toasts.Show({
        Title: texts => TextOf(texts, titleName),
        Text: texts => TextWith(texts, textName, SettingsName),
        Important: true,
    });
}

/**
 * Whether the error of a setting comes from a browser that blocks the storage of the page and .NET with it. The message
 * about .NET then names the cure of both.
 */
function IsBlocked(host: IUIHost, error: unknown): boolean {
    return host.DotNet === "Blocked" && error instanceof Error && IsSecurityError(error.cause);
}

/**
 * Reads the settings from the place that the host names. The host logs each error of that place, and a toast tells the
 * user when a setting could not be read, unless the message about a blocked .NET covers it, or could not be saved.
 */
export async function StartSettings(host: IUIHost, toasts: IToastCommands,
    languages: readonly ILanguage[]): Promise<ISettingsCommands> {
    const storage = host.Settings ?? PageStorage(window);
    const unread: unknown[] = [];

    /** Hands the host the text of the error. */
    function LogError(error: unknown): void {
        host.ReportError(ErrorText(error));
    }

    const settings = await ReadSettings(storage, languages, error => unread.push(error));
    unread.forEach(LogError);

    if (unread.some(error => !IsBlocked(host, error))) {
        ShowMessage(toasts, "UnreadableSettingsTitle", "UnreadableSettingsText");
    }

    return new SettingsCommands(settings, storage, languages, error => {
        LogError(error);
        ShowMessage(toasts, "UnsavedSettingsTitle", "UnsavedSettingsText");
    });
}