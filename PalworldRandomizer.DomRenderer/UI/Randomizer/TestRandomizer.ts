import type { IRandomizerRules } from "./IRandomizerRules.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The options of the group of the tests at a first start. */
const _firstOptions: SettingValues = { MethodFull: true, MethodCustomSize: false, MethodNone: false };

/** The value of each setting of the tests at a first start. Those that start with Method are options. */
export const FirstValues: SettingValues = {
    SpawnListSize: 50, WeightNightOnly: 1000, WeightCustom: [0, 60, 25], ..._firstOptions,
};

/** Whether the saved value is of the kind of the first one. */
function IsLike(value: unknown, first: SettingValue): value is SettingValue {
    return typeof value === typeof first;
}

/** The saved values, with the first one of each setting that has none of its kind. */
function GoodValues(saved: object): SettingValues {
    return Object.fromEntries(Object.entries(FirstValues).map(([name, first]) => {
        const value: unknown = Reflect.get(saved, name);
        return [name, IsLike(value, first) ? value : first] as const;
    }));
}

/** Rules for the settings of the tests, which replace a value of the wrong kind and keep one option of the group on. */
export function NewRules(): IRandomizerRules {
    return {
        Settings: [
            { Name: "SpawnListSize", Type: "int" },
            { Name: "WeightNightOnly", Type: "decimal" },
            { Name: "WeightCustom", Type: "int list" },
            { Name: "MethodFull", Type: "bool" },
            { Name: "MethodCustomSize", Type: "bool" },
            { Name: "MethodNone", Type: "bool" },
        ],
        SavedValues: GoodValues,
        ReleasedValues: GoodValues,
        SavedMembers: () => ({}),
        GroupStateOf: () => "On",
        SettledGroups: state => state,

        /** Gives the setting the value, and turns the other options off for one that is chosen. */
        ChangedValues(values, name, value) {
            const options = name in _firstOptions ? { ..._firstOptions, MethodFull: false } : {};
            return { ...values, ...options, [name]: value };
        },
    };
}