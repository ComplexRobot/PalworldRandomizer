import { WithGroup } from "./ChangedMembers.ts";
import type { IMemberChoice } from "./IMemberChoice.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { SettingValues } from "./SettingValues.ts";

/** Whether a member is on: as the switch of its group is, unless it is one of the changed members of the group. */
export function IsMemberOn(isGroupOn: boolean, changed: ReadonlySet<string>, name: string): boolean {
    return isGroupOn !== changed.has(name);
}

/** The settings after the user turned a member on or off alone. */
export function WithMember(state: IRandomizerState, choice: IMemberChoice): IRandomizerState {
    const { Group: group, Name: name, IsOn: isOn } = choice;
    const changed = state.ChangedMembers[group] ?? [];

    if (IsMemberOn(state.Values[group] === true, new Set(changed), name) === isOn) {
        return state;
    }

    const names = changed.includes(name) ? changed.filter(other => other !== name) : [...changed, name];
    return { ...state, ChangedMembers: WithGroup(state.ChangedMembers, group, names) };
}

/**
 * The areas that stay as they are in the game while the settings have the values, each by its key with the internal
 * name of the setting that keeps it.
 */
export function KeptAreas(settings: readonly IRandomizerSetting[],
    values: SettingValues): ReadonlyMap<string, string> {
    return new Map(settings.flatMap(({ Name: name, KeptArea: area }) =>
        area !== null && values[name] === true ? [[area, name] as const] : []));
}