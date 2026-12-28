import type { INumberLimits } from "../Shared/INumberLimits.ts";
import type { MemberKind } from "./MemberKind.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import type { SettingCondition } from "./SettingCondition.ts";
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

    /** The sign after the number, such as %, or null for a setting without one. */
    readonly Unit: string | null;

    /** The choices of a dropdown, or null for any other setting. */
    readonly Choices: readonly string[] | null;

    /** The category of the page that shows the setting. */
    readonly Category: RandomizerCategory;

    /**
     * What its members are, or null for a setting without members. A setting with members is the switch of a group of
     * them, and the user can also turn each of them on or off alone.
     */
    readonly MemberKind: MemberKind | null;

    /** The group of options of which exactly one is on, or null for a setting that is no option. */
    readonly Group: string | null;

    /** The internal name of the first setting of its row, which is its own name in a row of its own. */
    readonly Row: string;

    /** Which part of a row with several settings it is, or null in a row of its own. */
    readonly Control: string | null;

    /** The setting that holds the minimum of the range whose maximum this one holds, or null for any other setting. */
    readonly RangeStart: string | null;

    /** The setting that holds the level above which this one may not go, or null without one. */
    readonly Cap: string | null;

    /** The number that stands in for that of the setting as a cap while it has no effect, or null without one. */
    readonly Substitute: number | null;

    /** The places of the list that the page offers, or null for a setting without a list. */
    readonly Places: readonly number[] | null;

    /** Whether version 2.16.6 lowered a greater number in a file to the greatest one, and did not keep it. */
    readonly IsStrict: boolean;

    /** The limit that version 2.16.6 took for a number that it could not read, or null when it took the default. */
    readonly Unreadable: keyof INumberLimits | null;

    /** The key of the area that stays as it is in the game while the setting is on, or null without one. */
    readonly KeptArea: string | null;

    /** The condition under which the setting has no effect. An empty list never holds. */
    readonly NoEffect: SettingCondition;
}