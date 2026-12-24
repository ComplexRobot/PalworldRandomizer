import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { IUIHost } from "../Host/IUIHost.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
import { TextOf } from "../Texts/Texts.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { PageStorage } from "./PageStorage.ts";
import { ReadSettings } from "./SavedSettings.ts";
import { SettingsCommands } from "./SettingsCommands.ts";
import { SettingsName } from "./SettingsName.ts";

/** Shows a toast that stays until the user closes it and says that settings start with their default values. */
function ShowUnreadable(toasts: IToastCommands): void {
    toasts.Show({
        Title: texts => TextOf(texts, "UnreadableSettingsTitle"),
        Text: texts => TextOf(texts, "UnreadableSettingsText").replace("{0}", SettingsName),
        Important: true,
    });
}

/**
 * Whether the error of a setting comes from a browser that blocks the storage of the page and .NET with it. The message
 * about .NET then names the cure of both.
 */
function IsBlocked(host: IUIHost, error: unknown): boolean {
    return host.DotNet === "Blocked" && error instanceof Error && error.cause instanceof DOMException
        && error.cause.name === "SecurityError";
}

/**
 * Reads the settings from the place that the host names. The host logs each error of that place, and a toast tells the
 * user when a setting could not be read, unless the message about a blocked .NET covers it.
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
        ShowUnreadable(toasts);
    }

    return new SettingsCommands(settings, storage, languages, LogError);
}