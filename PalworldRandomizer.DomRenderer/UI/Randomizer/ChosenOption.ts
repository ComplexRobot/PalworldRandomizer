import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The values with the option on and the others of its group off. */
export function WithOption(settings: readonly IRandomizerSetting[], option: IRandomizerSetting,
    values: SettingValues): SettingValues {
    const group = settings.filter(setting => setting.Group === option.Group);
    return { ...values, ...Object.fromEntries(group.map(({ Name: name }) => [name, name === option.Name] as const)) };
}