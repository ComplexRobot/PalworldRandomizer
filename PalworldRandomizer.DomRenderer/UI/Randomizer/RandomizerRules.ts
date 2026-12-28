import { ChangedValues } from "./ChangedValues.ts";
import { GroupStateOf, SettledGroups } from "./GroupState.ts";
import type { IRandomizerRules } from "./IRandomizerRules.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import { SavedMembers } from "./SavedMembers.ts";
import { ReleasedValues, SavedValues } from "./SavedValues.ts";

/** The rules for the settings of Settings.yaml. */
export function RandomizerRules(): IRandomizerRules {
    return {
        Settings: RandomizerSettings,
        SavedValues: saved => SavedValues(RandomizerSettings, saved),
        ReleasedValues: saved => ReleasedValues(RandomizerSettings, saved),
        ChangedValues: (values, name, value) => ChangedValues(RandomizerSettings, values, name, value),
        SavedMembers: saved => SavedMembers(RandomizerSettings, saved),
        GroupStateOf: (state, members, group) => GroupStateOf(RandomizerSettings, state, members, group),
        SettledGroups: (state, members) => SettledGroups(RandomizerSettings, state, members),
    };
}