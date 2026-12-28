import { Clamp } from "../Shared/Clamp.ts";
import type { INumberLimits } from "../Shared/INumberLimits.ts";
import { WithOption } from "./ChosenOption.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import { FittedValues, LimitsOf } from "./SettingLimits.ts";
import { SettingNamed } from "./SettingNamed.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The value with each number in it moved to the nearest limit. */
function LimitedValue(value: SettingValue, limits: INumberLimits): SettingValue {
    if (typeof value === "object") {
        return value.map(number => Clamp(number, limits.Least, limits.Greatest));
    }

    return typeof value === "number" ? Clamp(value, limits.Least, limits.Greatest) : value;
}

/**
 * The values of all settings after the user gave the setting of the name the value. The value stops at the limits, the
 * maximum of a range goes up with its minimum, and a lower cap lowers the levels below it. An option that is chosen
 * turns off the others of its group. One option is always on, so turning one off changes nothing.
 */
export function ChangedValues(settings: readonly IRandomizerSetting[], values: SettingValues, name: string,
    value: SettingValue): SettingValues {
    const setting = SettingNamed(settings, name);

    if (setting.Group !== null) {
        return value === true ? WithOption(settings, setting, values) : values;
    }

    const limited = LimitedValue(value, LimitsOf(settings, setting, values));
    return FittedValues(settings, { ...values, [name]: limited });
}