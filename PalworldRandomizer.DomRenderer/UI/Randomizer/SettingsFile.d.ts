/** The file that lists the settings of the randomizer, which the bundler reads. Its first lines explain the fields. */
declare module "*/Metadata/Settings.yaml" {
    /** The kind of value that a setting holds. */
    export type SettingType = "bool" | "int" | "decimal" | "choice" | "int list";

    /** A value of a setting other than a list. */
    type SingleValue = boolean | number | string;

    /** The value of a setting, as the files of version 2.x hold it. A list has a number for each rarity from 0 on. */
    export type SettingValue = SingleValue | readonly number[];

    /**
     * A condition on the values of the settings. An object holds while each setting that it names has the value beside
     * it, and a list while one of its conditions holds.
     */
    export type SettingCondition = readonly SettingCondition[] | {
        /** The value that the setting of the name has to have, or under the name not a condition that may not hold. */
        readonly [name: string]: SingleValue | SettingCondition;
    };

    /** What the members of a setting are. */
    export type MemberKind = "areas" | "characters";

    /** The entry of one setting. */
    export interface ISettingEntry {
        /** The internal name of the setting. */
        readonly name: string;

        /** The kind of its value. */
        readonly type: SettingType;

        /** The value at a first start. */
        readonly default: SettingValue;

        /** The least number. */
        readonly min?: number;

        /** The greatest number. */
        readonly max?: number;

        /** The sign after the number. */
        readonly unit?: string;

        /** The choices of a dropdown. */
        readonly values?: readonly string[];

        /** The group of options to which the setting belongs. */
        readonly group?: string;

        /** The setting whose row this one shares. */
        readonly row?: string;

        /** Which part of its row the setting is. */
        readonly control?: string;

        /** The setting that holds the minimum of the range whose maximum this one holds. */
        readonly rangeStart?: string;

        /** The setting that holds the level above which this one may not go. */
        readonly cap?: string;

        /** The number that stands in for a cap while the setting has no effect. */
        readonly substitute?: number;

        /** The places of the list that the page offers. */
        readonly places?: readonly number[];

        /** Whether version 2.16.6 lowered a greater number in a file to the greatest one. */
        readonly strict?: boolean;

        /** The limit that version 2.16.6 took for a number that it could not read. */
        readonly unreadable?: "min" | "max";

        /** The key of the area that stays as it is in the game while the setting is on. */
        readonly keptArea?: string;

        /** The condition under which the setting has no effect. */
        readonly noEffect?: SettingCondition;
    }

    /** The group of the settings of one category. */
    export interface ISettingGroup {
        /** The name of the category, with spaces. */
        readonly category: string;

        /** What the members of each of its settings are. */
        readonly members?: MemberKind;

        /** The entries of its settings, in the order in which the page shows them. */
        readonly settings: readonly ISettingEntry[];
    }

    /** The groups in the order in which the page lists their categories. */
    const groups: readonly [ISettingGroup, ...ISettingGroup[]];
    export default groups;
}