import { FirstDateSettings } from "../Dates/FirstDateSettings.ts";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
import { English } from "../Languages/LanguageTexts.ts";
import type { ISettings } from "./ISettings.ts";
import { DateSettingsIn } from "./SavedDates.ts";
import { SettingsName } from "./SettingsName.ts";

/** The settings of a first start. */
const _defaults: ISettings = { Language: English, GameVersion: "", ...FirstDateSettings };

/** The number of spaces before each setting in the saved text. */
const _indentation = 4;

/** The value of a JSON text, which has to be an object. Throws when it is none. */
export function JsonObject(value: unknown): object {
    if (typeof value !== "object" || value === null || Array.isArray(value)) {
        throw new Error("It holds no JSON object.");
    }

    return value;
}

/** The object that the saved text holds, an empty one when nothing is saved. Throws when the text holds none. */
export function ParsedSettings(text: string | null): object {
    return JsonObject(text === null ? {} : JSON.parse(text));
}

/** The saved settings by their names. Reports why they cannot be read, and then gives none. */
async function ReadAll(storage: ISettingsStorage, report: (error: unknown) => void): Promise<object> {
    try {
        return ParsedSettings(await storage.Read());
    } catch (error: unknown) {
        report(new Error(`${SettingsName} could not be read. ${String(error)}`, { cause: error }));
        return {};
    }
}

/** The saved language, or the default one when none is saved. Reports a saved one that is not listed. */
function LanguageIn(saved: object, languages: readonly ILanguage[], report: (error: unknown) => void): string {
    const code = "Language" in saved ? saved.Language : _defaults.Language;
    const language = languages.find(listed => listed.code === code);

    if (language === undefined) {
        report(new Error(`${SettingsName} names a language that is not listed: ${JSON.stringify(code)}.`));
        return _defaults.Language;
    }

    return language.code;
}

/** The saved version of the game, or an empty one when none is saved. Reports a saved one that is no text. */
function GameVersionIn(saved: object, report: (error: unknown) => void): string {
    const version = "GameVersion" in saved ? saved.GameVersion : _defaults.GameVersion;

    if (typeof version !== "string") {
        report(new Error(`${SettingsName} holds a game version that is no text: ${JSON.stringify(version)}.`));
        return _defaults.GameVersion;
    }

    return version;
}

/** Reads the settings. Reports each error, and gives every setting that cannot be read its default value. */
export async function ReadSettings(storage: ISettingsStorage, languages: readonly ILanguage[],
    report: (error: unknown) => void): Promise<ISettings> {
    const saved = await ReadAll(storage, report);
    return {
        Language: LanguageIn(saved, languages, report),
        GameVersion: GameVersionIn(saved, report),
        ...DateSettingsIn(saved, report),
    };
}

/** The settings that a change of some keeps, none when the text cannot be read. */
export function KeptSettings(text: string | null): object {
    try {
        return ParsedSettings(text);
    } catch {
        return {};
    }
}

/** The saved text with the changed settings in it. It keeps the others, also what another copy of the app saved. */
export function ChangedText(text: string | null, changed: object): string {
    return JSON.stringify({ ...KeptSettings(text), ...changed }, null, _indentation);
}