import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { IUIHost } from "../Host/IUIHost.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
import { type LanguageTexts, TextsIn } from "../Languages/LanguageTexts.ts";
import { TextOf } from "../Texts/Texts.ts";
import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { PageStorage } from "./PageStorage.ts";
import { ReadSettings } from "./SavedSettings.ts";
import { SettingsCommands } from "./SettingsCommands.ts";
import { SettingsName } from "./SettingsName.ts";

/** Shows a toast that stays until the user closes it and says that settings start with their default values. */
function ShowUnreadable(toasts: IToastCommands, languageTexts: LanguageTexts, code: string): void {
    const texts = TextsIn(languageTexts, code);
    toasts.Show({
        Title: TextOf(texts, "UnreadableSettingsTitle"),
        Text: TextOf(texts, "UnreadableSettingsText").replace("{0}", SettingsName),
        Important: true,
    });
}

/**
 * Reads the settings from the place that the host names. The host logs each error of that place, and a toast tells the
 * user when a setting could not be read.
 */
export async function StartSettings(host: IUIHost, toasts: IToastCommands, languages: readonly ILanguage[],
    languageTexts: LanguageTexts): Promise<ISettingsCommands> {
    const storage = host.Settings ?? PageStorage(window);
    const unread: unknown[] = [];

    /** Hands the host the text of the error. */
    function LogError(error: unknown): void {
        host.ReportError(ErrorText(error));
    }

    const settings = await ReadSettings(storage, languages, error => unread.push(error));
    unread.forEach(LogError);

    if (unread.length > 0) {
        ShowUnreadable(toasts, languageTexts, settings.Language);
    }

    return new SettingsCommands(settings, storage, languages, LogError);
}