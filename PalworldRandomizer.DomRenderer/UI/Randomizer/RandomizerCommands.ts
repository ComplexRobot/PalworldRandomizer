import { createStore, type StoreApi } from "zustand/vanilla";
import type { IGameLists } from "../Host/IGameLists.js";
import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import { ChangedText } from "../Settings/SavedSettings.ts";
import { WithGroup } from "./ChangedMembers.ts";
import { type GroupMembers, MembersIn } from "./GroupMembers.ts";
import type { IMemberChoice } from "./IMemberChoice.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { ISaveListener } from "./ISaveListener.ts";
import { WithMember } from "./MemberRules.ts";
import { WithMembers } from "./MemberSwitches.ts";
import { SameJson } from "./SameJson.ts";
import { ChangedState } from "./SavedRandomizer.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { StateChange } from "./StateChange.ts";

/** The settings of the randomizer, of which the storage takes each change. */
export class RandomizerCommands implements IRandomizerCommands {
    /** The settings. */
    private readonly _store: StoreApi<IRandomizerState>;

    /** The areas and the characters of the loaded game, or null while none is loaded. */
    private readonly _lists: StoreApi<IGameLists | null> = createStore<IGameLists | null>(() => null);

    /** The members of each group in the loaded game, or null while none is loaded. */
    private readonly _members: StoreApi<GroupMembers | null> = createStore<GroupMembers | null>(() => null);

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

    /** The areas and the characters of the loaded game in the order of the page, or null while none is loaded. */
    public get Lists(): IRandomizerCommands["Lists"] {
        return this._lists;
    }

    /** The members of each group in the loaded game, or null while none is loaded. */
    public get Members(): IRandomizerCommands["Members"] {
        return this._members;
    }

    /** Takes the lists of the loaded game, or null once it is no longer loaded. This changes no setting. */
    public UseGameLists(lists: IGameLists | null): void {
        this._lists.setState(lists, true);
        this._members.setState(lists === null ? null : MembersIn(lists), true);
    }

    /**
     * Gives the setting of the name the value, and other settings those that then fit. All members of a group take the
     * value of its setting. Does nothing when the setting and its members have the value already.
     */
    public ChangeValue(name: string, value: SettingValue): void {
        this.ChangeGroups(state => ({
            ...state,
            Values: this._rules.ChangedValues(state.Values, name, value),
            ChangedMembers: WithGroup(state.ChangedMembers, name, []),
        }));
    }

    /** Turns all members of the group off when all of them are on, and on otherwise. */
    public SwitchGroup(group: string): void {
        const shown = this._rules.GroupStateOf(this._store.getState(), this._members.getState(), group);
        this.ChangeValue(group, shown !== "On");
    }

    /**
     * Turns the member of a group on or off alone. Once all members of the group have the same state, its setting takes
     * it. Throws for a member that the group does not have in the loaded game, and then changes nothing.
     */
    public ChangeMember(choice: IMemberChoice): void {
        this.RequireMembers(choice.Group, [choice.Name]);
        this.ChangeGroups(state => WithMember(state, choice));
    }

    /**
     * Turns the members of each group on or off at once, as a call for each of them would. Throws for a member that its
     * group does not have in the loaded game, and then changes nothing.
     */
    public ChangeMembers(members: GroupMembers, isOn: boolean): void {
        members.forEach((names, group) => {
            this.RequireMembers(group, names);
        });
        this.ChangeGroups(state => WithMembers(state, members, isOn));
    }

    /**
     * Chooses whether each start brings back the saved values. Turning that on saves all present values. While it is
     * off, each start has the default ones.
     */
    public ChooseAutoRestore(isOn: boolean): void {
        const present = this._store.getState();
        this.Change(state => isOn ? { ...present, AutoRestore: true } : { ...state, AutoRestore: false });
    }

    /** Throws unless the group has all of the members in the loaded game. */
    private RequireMembers(group: string, names: readonly string[]): void {
        const present = new Set(this._members.getState()?.get(group));
        const missing = names.find(name => !present.has(name));

        if (missing !== undefined) {
            throw new Error(`The group ${group} of the loaded game has no member with the name ${missing}.`);
        }
    }

    /** Makes the change, after which the setting of a group takes the state that all of its members then have. */
    private ChangeGroups(change: StateChange): void {
        const members = this._members.getState();
        this.Change(state => this._rules.SettledGroups(change(state), members));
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
        const next = ChangedState(this._rules, text, this._store.getState(),
            saved => changes.reduce((state, change) => change(state), saved));
        return ChangedText(null, next);
    }
}