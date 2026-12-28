import { Clamp } from "../Shared/Clamp.ts";
import type { INumberLimits } from "../Shared/INumberLimits.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import { Holds } from "./SettingCondition.ts";
import { SettingNamed } from "./SettingNamed.ts";
import { NumberIn, type SettingValues } from "./SettingValues.ts";

/** The limits that the values of other settings give the setting, which are endless where none does. */
function LimitsOfOthers(settings: readonly IRandomizerSetting[], setting: IRandomizerSetting,
    values: SettingValues): INumberLimits {
    const least = setting.RangeStart === null ? -Infinity : NumberIn(values, setting.RangeStart);

    if (setting.Cap === null) {
        return { Least: least, Greatest: Infinity };
    }

    const { Substitute: substitute, NoEffect: noEffect } = SettingNamed(settings, setting.Cap);
    const isReplaced = substitute !== null && Holds(noEffect, values);
    return { Least: least, Greatest: isReplaced ? substitute : NumberIn(values, setting.Cap) };
}

/**
 * The least and the greatest value that the number of the setting, or each number of its list, can take while the
 * settings have the values. The greatest one is never below the least one.
 */
export function LimitsOf(settings: readonly IRandomizerSetting[], setting: IRandomizerSetting,
    values: SettingValues): INumberLimits {
    const others = LimitsOfOthers(settings, setting, values);
    const least = Math.max(setting.Least ?? -Infinity, others.Least);
    return { Least: least, Greatest: Math.max(least, Math.min(setting.Greatest ?? Infinity, others.Greatest)) };
}

/**
 * The values with each number moved to the nearest limit that another setting gives it. The minimum of a range has to
 * stand before its maximum in the list.
 */
export function FittedValues(settings: readonly IRandomizerSetting[], values: SettingValues): SettingValues {
    return settings.filter(setting => setting.RangeStart !== null || setting.Cap !== null)
        .reduce<SettingValues>((fitted, setting) => {
            const limits = LimitsOfOthers(settings, setting, fitted);
            const value = Clamp(NumberIn(fitted, setting.Name), limits.Least, limits.Greatest);
            return { ...fitted, [setting.Name]: value };
        }, values);
}