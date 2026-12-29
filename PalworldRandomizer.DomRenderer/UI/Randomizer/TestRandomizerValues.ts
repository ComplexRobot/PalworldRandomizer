import type { ChangedMembers } from "./ChangedMembers.ts";
import { DefaultValues } from "./DefaultValues.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { MemberKind } from "./MemberKind.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The default values of the settings of the randomizer with the changes. */
export function ValuesWith(changes: SettingValues): SettingValues {
    return { ...DefaultValues(RandomizerSettings), ...changes };
}

/** The settings with the changes of the default values and with the changed members. */
export function StateWith(changes: SettingValues, changed: ChangedMembers): IRandomizerState {
    return { AutoRestore: true, Values: ValuesWith(changes), ChangedMembers: changed };
}

/** The changes that turn off every group of the kind. */
export function AllOff(kind: MemberKind): SettingValues {
    return Object.fromEntries(RandomizerSettings.filter(setting => setting.MemberKind === kind)
        .map(setting => [setting.Name, false] as const));
}