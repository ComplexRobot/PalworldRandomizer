import { DefaultValues } from "./DefaultValues.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The default values of the settings of the randomizer with the changes. */
export function ValuesWith(changes: SettingValues): SettingValues {
    return { ...DefaultValues(RandomizerSettings), ...changes };
}