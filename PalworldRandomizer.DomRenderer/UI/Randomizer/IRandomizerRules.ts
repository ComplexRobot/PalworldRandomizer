import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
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
}