import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
import { FirstSettings } from "./FirstSettings.ts";
import type { ISettings } from "./ISettings.ts";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { ChangedText } from "./SavedSettings.ts";
import { SettingsCommands } from "./SettingsCommands.ts";

/** A storage in memory that holds the last of the texts, to which each change adds the new one. */
export function MemoryStorage(texts: string[] = []): ISettingsStorage {
    return {
        Read: () => Promise.resolve(texts.at(-1) ?? null),

        /** Adds the new text. */
        Change(change) {
            texts.push(change(texts.at(-1) ?? null));
            return Promise.resolve();
        },
    };
}

/** The settings with the language of the code, as the app saves them. */
export function SavedText(code: string): string {
    return ChangedText(null, { Language: code });
}

/** Throws the error, which no test expects. */
function Fail(error: unknown): void {
    throw new Error("The settings reported an error.", { cause: error });
}

/** Languages with the codes. */
export function LanguagesOf(...codes: readonly string[]): readonly ILanguage[] {
    return codes.map((code): ILanguage => ({ code, country: code.toUpperCase(), name: `Language ${code}` }));
}

/** The languages that the app of a test offers: English, French, German, Japanese and Korean. */
export function TestLanguages(): readonly ILanguage[] {
    return LanguagesOf("en", "fr", "de", "ja", "ko");
}

/** Settings of an app that starts with the saved language of the code, one of TestLanguages, and the saved others. */
export function NewSettings(code: string, others: Partial<ISettings> = {}): ISettingsCommands {
    return new SettingsCommands({ ...FirstSettings, ...others, Language: code }, MemoryStorage(), TestLanguages(),
        Fail);
}