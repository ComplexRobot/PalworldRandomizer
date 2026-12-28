import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The values of the settings at a first start. */
export function DefaultValues(settings: readonly IRandomizerSetting[]): SettingValues {
    return Object.fromEntries(settings.map(setting => [setting.Name, setting.Default] as const));
}