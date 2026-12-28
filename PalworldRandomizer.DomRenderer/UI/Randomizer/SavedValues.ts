import { Clamp } from "../Shared/Clamp.ts";
import { WithOption } from "./ChosenOption.ts";
import { DefaultValues } from "./DefaultValues.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import { ReadBoolean, ReadNumber } from "./ReadableValue.ts";
import { FittedValues, LimitsOf } from "./SettingLimits.ts";
import type { SettingValue } from "./SettingValue.ts";
import { NumberIn, type SettingValues } from "./SettingValues.ts";

/** The number of the setting for the saved one, or for undefined when none is saved. */
function NumberFor(settings: readonly IRandomizerSetting[], setting: IRandomizerSetting, saved: unknown,
    values: SettingValues): number {
    const limits = LimitsOf(settings, setting.IsStrict ? setting : { ...setting, Greatest: null }, values);
    const start = NumberIn(DefaultValues([setting]), setting.Name);
    const other = setting.Unreadable === null ? start : limits[setting.Unreadable];
    const value = saved === undefined ? start : ReadNumber(saved, setting.Type, other);
    return Clamp(value, limits.Least, limits.Greatest);
}

/** The list of the default value with the saved numbers in the places that the page offers, none below the least. */
function ListFor(setting: IRandomizerSetting, saved: unknown): SettingValue {
    if (typeof setting.Default !== "object" || !Array.isArray(saved)) {
        return setting.Default;
    }

    const numbers: readonly unknown[] = saved;
    return setting.Default.map((start, place) => setting.Places?.includes(place) === true
        ? Math.max(ReadNumber(numbers[place], setting.Type, start), setting.Least ?? -Infinity) : start);
}

/** The value of the setting for the saved one, or for undefined when none is saved. */
function ValueFor(settings: readonly IRandomizerSetting[], setting: IRandomizerSetting, saved: unknown,
    values: SettingValues): SettingValue {
    switch (setting.Type) {
        case "bool":
            return ReadBoolean(saved, setting.Default);
        case "int":
        case "decimal":
            return NumberFor(settings, setting, saved, values);
        case "choice":
            return setting.Choices?.find(choice => choice === saved) ?? setting.Default;
        case "int list":
            return ListFor(setting, saved);
    }
}

/** The values with one option on in each group: the last one that is on, or the default one when none is. */
function WithOneOption(settings: readonly IRandomizerSetting[], values: SettingValues): SettingValues {
    const groups = Map.groupBy(settings.filter(setting => setting.Group !== null), setting => setting.Group);
    return [...groups.values()].reduce((chosen, options) => {
        const option = options.findLast(({ Name: name }) => values[name] === true)
            ?? options.find(({ Default: start }) => start === true);
        return option === undefined ? chosen : WithOption(settings, option, chosen);
    }, values);
}

/**
 * The values of all settings for those that the app saved, an object with the internal names as its keys. A setting
 * that is missing gets its default value, and so does one whose value the app cannot read, except that some numbers
 * then get one of their limits. A number outside its limits moves to the nearest one. A number above the greatest one
 * that the page offers stays, unless the setting is strict.
 */
export function SavedValues(settings: readonly IRandomizerSetting[], saved: object): SettingValues {
    // The cap of a level can stand below it in the list, so it is read before.
    const ordered = [...settings.filter(setting => setting.Cap === null),
        ...settings.filter(setting => setting.Cap !== null)];
    const values = ordered.reduce<SettingValues>((read, setting) => ({
        ...read, [setting.Name]: ValueFor(settings, setting, Reflect.get(saved, setting.Name), read),
    }), {});
    return WithOneOption(settings, values);
}

/**
 * The values of all settings for those in a file of version 2.x, as version 2.16.6 read them. It lowered four levels to
 * the level cap even while the cap was off. The limit that then holds in the randomizer lowers them after that.
 */
export function ReleasedValues(settings: readonly IRandomizerSetting[], saved: object): SettingValues {
    return FittedValues(settings, SavedValues(settings.map(setting => ({ ...setting, Substitute: null })), saved));
}