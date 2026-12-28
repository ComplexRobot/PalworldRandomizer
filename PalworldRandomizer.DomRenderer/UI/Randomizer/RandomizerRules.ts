import { ChangedValues } from "./ChangedValues.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import { ReleasedValues, SavedValues } from "./SavedValues.ts";

/** The rules for the settings of Settings.yaml. */
export function RandomizerRules(): IRandomizerRules {
    return {
        Settings: RandomizerSettings,
        SavedValues: saved => SavedValues(RandomizerSettings, saved),
        ReleasedValues: saved => ReleasedValues(RandomizerSettings, saved),
        ChangedValues: (values, name, value) => ChangedValues(RandomizerSettings, values, name, value),
    };
}