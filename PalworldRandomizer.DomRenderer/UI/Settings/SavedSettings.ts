import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
import type { ISettings } from "./ISettings.ts";
import type { KnownValue } from "./KnownValue.ts";
import { DateSettingsIn } from "./SavedDates.ts";
import { SavedValue } from "./SavedValue.ts";
import { SettingsName } from "./SettingsName.ts";

/** The number of spaces before each setting in the saved text. */
const _indentation = 4;

/** The object that the saved text holds, an empty one when nothing is saved. Throws when the text holds none. */
function ParsedSettings(text: string | null): object {
    const saved: unknown = text === null ? {} : JSON.parse(text);

    if (typeof saved !== "object" || saved === null || Array.isArray(saved)) {
        throw new Error("It holds no JSON object.");
    }

    return saved;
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

/** Whether the saved value is a text. */
function IsText(value: unknown): value is string {
    return typeof value === "string";
}

/** The check that a saved value is the code of one of the languages. */
function IsCodeIn(languages: readonly ILanguage[]): KnownValue<string> {
    return (value): value is string => languages.some(language => language.code === value);
}

/** Reads the settings. Reports each error, and gives every setting that cannot be read its first value. */
export async function ReadSettings(storage: ISettingsStorage, languages: readonly ILanguage[],
    report: (error: unknown) => void): Promise<ISettings> {
    const saved = await ReadAll(storage, report);
    return {
        Language: SavedValue(saved, "Language", IsCodeIn(languages), report),
        GameVersion: SavedValue(saved, "GameVersion", IsText, report),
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