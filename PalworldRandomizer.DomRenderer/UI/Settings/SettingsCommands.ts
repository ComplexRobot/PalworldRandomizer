import { createStore, type StoreApi } from "zustand/vanilla";
import { FileDateFormatFault } from "../Dates/FileDateFormat.ts";
import type { IDateSettings } from "../Dates/IDateSettings.ts";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import type { ILanguage } from "../Languages/ILanguage.ts";
import type { ISettings } from "./ISettings.ts";
import type { ISettingsCommands } from "./ISettingsCommands.ts";
import { ChangedText } from "./SavedSettings.ts";

/** The settings of the app, of which the storage takes each change. */
export class SettingsCommands implements ISettingsCommands {
    /** The settings. */
    private readonly _store: StoreApi<ISettings>;

    /** The place that keeps the settings. */
    private readonly _storage: ISettingsStorage;

    /** The languages that the user can choose. */
    private readonly _languages: readonly ILanguage[];

    /** Takes the error of each change that was not saved. */
    private readonly _report: (error: unknown) => void;

    /** Settles once every change so far is saved or reported. */
    private _saved: Promise<void> = Promise.resolve();

    /** Starts with the settings that the storage held. */
    public constructor(settings: ISettings, storage: ISettingsStorage, languages: readonly ILanguage[],
        report: (error: unknown) => void) {
        this._store = createStore<ISettings>(() => settings);
        this._storage = storage;
        this._languages = languages;
        this._report = report;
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

        this.Change({ Language: code });
    }

    /** Notes the version of the game from which the app loaded the game data. Does nothing for the noted one. */
    public NoteGameVersion(version: string): void {
        if (version !== this._store.getState().GameVersion) {
            this.Change({ GameVersion: version });
        }
    }

    /**
     * Chooses the settings about dates and times. Throws for a date format for file names that is not good, and then
     * changes nothing.
     */
    public ChooseDates(chosen: Partial<IDateSettings>): void {
        const { FileDateFormat: format } = chosen;

        if (format !== undefined && FileDateFormatFault(format) !== null) {
            throw new Error(`The date format ${JSON.stringify(format)} gives names that not every system allows.`);
        }

        this.Change(chosen);
    }

    /** Changes the settings at once and saves them after the changes before. A change that is not saved stays. */
    private Change(changed: Partial<ISettings>): void {
        this._store.setState(changed);
        this._saved = this._saved.then(() => this._storage.Change(text => ChangedText(text, changed)))
            .catch(this._report);
    }
}