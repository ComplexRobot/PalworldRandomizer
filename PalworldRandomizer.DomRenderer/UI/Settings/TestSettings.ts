import { FirstDateSettings } from "../Dates/FirstDateSettings.ts";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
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

/** A storage that the browser does not let the page read. */
export function BlockedStorage(): ISettingsStorage {
    return {
        ...MemoryStorage(), Read: () => Promise.reject(new DOMException("Access is denied.", "SecurityError")),
    };
}

/** The storage, which refuses its first changes with the errors in their order and takes each later one. */
export function RefusingStorage(storage: ISettingsStorage, refusals: readonly Error[]): ISettingsStorage {
    const left = [...refusals];
    return {
        ...storage,

        /** Refuses the change with the next error, or hands it to the storage when none is left. */
        Change(change) {
            const refusal = left.shift();
            return refusal === undefined ? storage.Change(change) : Promise.reject(refusal);
        },
    };
}

/** Waits until the storage took or refused each change so far. */
export function WaitForStorage(): Promise<void> {
    return new Promise(resolve => {
        setTimeout(resolve, 0);
    });
}

/** The settings with the language of the code, as the app saves them. */
export function SavedText(code: string): string {
    return ChangedText(null, { Language: code });
}

/** Throws the error, which no test expects. */
export function Fail(error: unknown): void {
    throw new Error("The settings reported an error.", { cause: error });
}

/** Languages with the codes. */
export function LanguagesOf(...codes: readonly string[]): readonly ILanguage[] {
    return codes.map((code): ILanguage => ({ code, country: code.toUpperCase(), name: `Language ${code}` }));
}

/**
 * Settings of an app that starts with the saved language of the code, which offers English, French and German, and that
 * loaded the version of the game last, or none.
 */
export function NewSettings(code: string, gameVersion = ""): ISettingsCommands {
    return new SettingsCommands({ Language: code, GameVersion: gameVersion, ...FirstDateSettings }, MemoryStorage(),
        LanguagesOf("en", "fr", "de"), Fail);
}