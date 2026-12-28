import type { SwitchState } from "../Shared/SwitchState.ts";
import type { ChangedMembers } from "./ChangedMembers.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The settings of the randomizer and the rules that keep their values good. */
export interface IRandomizerRules {
    /** The name and the type of each setting. */
    readonly Settings: readonly Pick<IRandomizerSetting, "Name" | "Type">[];

    /**
     * The values of all settings for those that the app saved, by the internal names. A setting that is missing has its
     * default value, and one whose value is not good has another one.
     */
    SavedValues(saved: object): SettingValues;

    /** The values of all settings for those that a file of version 2.x holds, corrected as version 2.16.6 did it. */
    ReleasedValues(saved: object): SettingValues;

    /** The values of all settings after the user gave the setting of the name the value. */
    ChangedValues(values: SettingValues, name: string, value: SettingValue): SettingValues;

    /**
     * The changed members of every group in those that the app saved, by the internal names of the settings. A group
     * has an empty list when it is missing or no list of names is there.
     */
    SavedMembers(saved: object): ChangedMembers;

    /** What the switch of the group shows, whose members the loaded game gives, or null while none is loaded. */
    GroupStateOf(state: IRandomizerState, members: GroupMembers | null, group: string): SwitchState;

    /**
     * The settings with the switch of each group turned whose members all have the other state. The loaded game gives
     * the members, which are null while none is loaded.
     */
    SettledGroups(state: IRandomizerState, members: GroupMembers | null): IRandomizerState;
}