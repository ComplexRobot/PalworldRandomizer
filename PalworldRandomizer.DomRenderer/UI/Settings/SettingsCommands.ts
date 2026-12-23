import { createJSONStorage, persist, type StateStorage } from "zustand/middleware";
import { createStore, type StoreApi } from "zustand/vanilla";
import type { ILanguage } from "../Languages/ILanguage.ts";
import { English } from "../Languages/LanguageTexts.ts";
import type { ISettings } from "./ISettings.ts";
import type { ISettingsCommands } from "./ISettingsCommands.ts";

/** The key under which the storage holds the settings. */
export const SettingsKey = "Palworld-Randomizer/Config/Setup.json";

/** The settings of a first start. */
const _defaults: ISettings = { Language: English };

/** The saved settings, or the present ones when the saved value holds none. */
function SettingsFrom(saved: unknown, present: ISettings): ISettings {
    return typeof saved === "object" && saved !== null && "Language" in saved && typeof saved.Language === "string"
        ? { Language: saved.Language } : present;
}

/** The settings of the app, which start as the storage holds them and which the storage takes after each change. */
export class SettingsCommands implements ISettingsCommands {
    /** The settings. */
    private readonly _store: StoreApi<ISettings>;

    /** The languages that the user can choose. */
    private readonly _languages: readonly ILanguage[];

    /** Reads the settings from the storage. Reports the error when that fails, and then starts with the defaults. */
    public constructor(storage: StateStorage, languages: readonly ILanguage[], report: (error: unknown) => void) {
        this._languages = languages;
        this._store = createStore<ISettings>()(persist(() => _defaults, {
            name: SettingsKey,
            storage: createJSONStorage(() => storage),
            merge: SettingsFrom,
            onRehydrateStorage: () => (...[, error]) => {
                if (error !== undefined) {
                    report(error);
                }
            },
        }));
    }

    /** The settings, which only the commands change. */
    public get State(): ISettingsCommands["State"] {
        return this._store;
    }

    /** Chooses the language of the code. Throws for a language that is not listed, and then changes nothing. */
    public ChooseLanguage(code: string): void {
        if (!this._languages.some(language => language.code === code)) {
            throw new Error(`The language list holds no language with the code ${code}.`);
        }

        this._store.setState({ Language: code });
    }
}