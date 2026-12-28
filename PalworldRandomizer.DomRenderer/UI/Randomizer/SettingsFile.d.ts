/** The file that lists the settings of the randomizer, which the bundler reads. Its first lines explain the fields. */
declare module "*/Metadata/Settings.yaml" {
    /** The kind of value that a setting holds. */
    export type SettingType = "bool" | "int" | "decimal" | "choice" | "int list";

    /** A value of a setting other than a list. */
    type SingleValue = boolean | number | string;

    /**
     * A condition on the values of the settings. An object holds while each setting that it names has the value beside
     * it, and a list while one of its conditions holds.
     */
    export type SettingCondition = readonly SettingCondition[] | {
        /** The value that the setting of the name has to have, or under the name not a condition that may not hold. */
        readonly [name: string]: SingleValue | SettingCondition;
    };

    /** The value that stands in for the value of a setting while a condition holds. */
    export interface ISubstitute {
        /** The condition. */
        readonly when: SettingCondition;

        /** The value in the place of that of the setting. */
        readonly value: number;
    }

    /** The entry of one setting. */
    interface ISettingEntry {
        /** The internal name of the setting. */
        readonly name: string;

        /** The kind of its value. */
        readonly type: SettingType;

        /** The value at a first start. */
        readonly default: SingleValue | readonly number[];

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

        /** The category of the page. */
        readonly category?: string;

        /** The setting whose row this one shares. */
        readonly row?: string;

        /** Which part of its row the setting is. */
        readonly control?: string;

        /** The setting that holds the minimum of the range whose maximum this one holds. */
        readonly rangeStart?: string;

        /** The setting that holds the level above which this one may not go. */
        readonly cap?: string;

        /** The value that stands in for a cap. */
        readonly substitute?: ISubstitute;

        /** The places of the list that the page offers. */
        readonly places?: readonly number[];

        /** Whether version 2.16.6 lowered a greater number in a file to the greatest one. */
        readonly strict?: boolean;

        /** The limit that version 2.16.6 took for a number that it could not read. */
        readonly unreadable?: "Least" | "Greatest";

        /** The condition under which the setting has no effect. */
        readonly noEffect?: SettingCondition;
    }

    /** The settings in the order in which the page shows them. */
    const settings: readonly ISettingEntry[];
    export default settings;
}