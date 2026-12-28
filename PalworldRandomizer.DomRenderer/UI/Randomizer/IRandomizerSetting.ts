import type { SettingType } from "./SettingType.ts";
import type { SettingValue } from "./SettingValue.ts";

/** A setting of the randomizer. */
export interface IRandomizerSetting {
    /** The internal name, by which the randomizer and the files of version 2.x know the setting. */
    readonly Name: string;

    /** The kind of its value. */
    readonly Type: SettingType;

    /** The value at a first start. */
    readonly Default: SettingValue;

    /** The least number, also of each number in a list, or null for a setting without numbers. */
    readonly Least: number | null;

    /** The greatest number, also of each number in a list, or null for a setting without numbers. */
    readonly Greatest: number | null;

    /** The choices of a dropdown, or null for any other setting. */
    readonly Choices: readonly string[] | null;
}