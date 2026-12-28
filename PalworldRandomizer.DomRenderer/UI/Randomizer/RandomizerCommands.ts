import { createStore, type StoreApi } from "zustand/vanilla";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import { ChangedText } from "../Settings/SavedSettings.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { ISaveListener } from "./ISaveListener.ts";
import { SameJson } from "./SameJson.ts";
import { KeptState } from "./SavedRandomizer.ts";
import type { SettingValue } from "./SettingValue.ts";

/** A change of the user, which the settings on the page and the saved ones take alike. */
type StateChange = (state: IRandomizerState) => IRandomizerState;

/** The settings of the randomizer, of which the storage takes each change. */
export class RandomizerCommands implements IRandomizerCommands {
    /** The settings. */
    private readonly _store: StoreApi<IRandomizerState>;

    /** The place that keeps the settings. */
    private readonly _storage: ISettingsStorage;

    /** The rules that keep the values good. */
    private readonly _rules: IRandomizerRules;

    /** Learns how each saving ends. */
    private readonly _listener: ISaveListener;

    /** The changes that the storage has not taken yet, in their order. */
    private _unsaved: readonly StateChange[] = [];

    /** Settles once the storage took or refused every change so far. */
    private _saved: Promise<void> = Promise.resolve();

    /** Starts with the settings that the app shows first. */
    public constructor(state: IRandomizerState, storage: ISettingsStorage, rules: IRandomizerRules,
        listener: ISaveListener) {
        this._store = createStore<IRandomizerState>(() => state);
        this._storage = storage;
        this._rules = rules;
        this._listener = listener;
    }

    /** The settings, which only the commands change. */
    public get State(): IRandomizerCommands["State"] {
        return this._store;
    }

    /**
     * Gives the setting of the name the value, and other settings those that then fit. Does nothing when the setting
     * has the value already.
     */
    public ChangeValue(name: string, value: SettingValue): void {
        this.Change(state => ({ ...state, Values: this._rules.ChangedValues(state.Values, name, value) }));
    }

    /**
     * Chooses whether each start brings back the saved values. Turning that on saves all present values. While it is
     * off, each start has the default ones.
     */
    public ChooseAutoRestore(isOn: boolean): void {
        const { Values: present } = this._store.getState();
        this.Change(state => ({ AutoRestore: isOn, Values: isOn ? present : state.Values }));
    }

    /** Changes the settings at once and saves them after the changes before. A change that is not saved stays. */
    private Change(change: StateChange): void {
        const before = this._store.getState();
        const after = change(before);

        if (SameJson(before, after)) {
            return;
        }

        this._store.setState(after);
        this._unsaved = [...this._unsaved, change];
        this._saved = this._saved.then(() => this.Save());
    }

    /** Saves the changes that are not saved yet, also those that failed before. */
    private async Save(): Promise<void> {
        const changes = this._unsaved;

        if (changes.length === 0) {
            return;
        }

        try {
            await this._storage.Change(text => this.TextAfter(text, changes));
            this._unsaved = this._unsaved.slice(changes.length);
            this._listener.Succeed();
        } catch (error: unknown) {
            this._listener.Fail(error);
        }
    }

    /**
     * The saved text after the changes. They change what another copy of the app saved meanwhile, so that it stays. All
     * settings of the page take the place of a text that is missing or cannot be read.
     */
    private TextAfter(text: string | null, changes: readonly StateChange[]): string {
        const kept = KeptState(this._rules, text);
        const next = kept === null ? this._store.getState() : changes.reduce((state, change) => change(state), kept);
        return ChangedText(null, next);
    }
}