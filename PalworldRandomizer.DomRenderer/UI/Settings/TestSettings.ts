import type { StateStorage, StorageValue } from "zustand/middleware";
import type { ILanguage } from "../Languages/ILanguage.ts";
import type { ISettings } from "./ISettings.ts";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { SettingsCommands, SettingsKey } from "./SettingsCommands.ts";

/** A storage in memory that holds the entries, which each write changes. */
export function MemoryStorage(entries = new Map<string, string>()): StateStorage {
    return {
        getItem: key => entries.get(key) ?? null,

        /** Keeps the value among the entries. */
        setItem(key, value) {
            entries.set(key, value);
        },

        /** Takes the value from the entries. */
        removeItem(key) {
            entries.delete(key);
        },
    };
}

/** The settings with the language of the code, as the storage holds them. */
export function SavedText(code: string): string {
    const saved: StorageValue<ISettings> = { state: { Language: code }, version: 0 };
    return JSON.stringify(saved);
}

/** Throws the error, which no test expects. */
function Fail(error: unknown): void {
    throw new Error("The settings reported an error.", { cause: error });
}

/** Languages with the codes. */
export function LanguagesOf(...codes: readonly string[]): readonly ILanguage[] {
    return codes.map((code): ILanguage => ({ code, country: code.toUpperCase(), name: `Language ${code}` }));
}

/** Settings of an app that starts with the saved language of the code, which offers English, French and German. */
export function NewSettings(code: string): ISettingsCommands {
    return new SettingsCommands(MemoryStorage(new Map([[SettingsKey, SavedText(code)]])), LanguagesOf("en", "fr", "de"),
        Fail);
}