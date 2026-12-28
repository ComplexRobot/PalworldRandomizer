import { WithGroup } from "./ChangedMembers.ts";
import type { IMemberChoice } from "./IMemberChoice.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { SettingValues } from "./SettingValues.ts";

/** Whether the member of the group is on: as the switch of the group is, unless the user changed the member alone. */
export function IsMemberOn(state: IRandomizerState, group: string, name: string): boolean {
    const isChanged = state.ChangedMembers[group]?.includes(name) === true;
    return (state.Values[group] === true) !== isChanged;
}

/** The settings after the user turned a member on or off alone. */
export function WithMember(state: IRandomizerState, choice: IMemberChoice): IRandomizerState {
    const { Group: group, Name: name, IsOn: isOn } = choice;

    if (IsMemberOn(state, group, name) === isOn) {
        return state;
    }

    const changed = state.ChangedMembers[group] ?? [];
    const names = changed.includes(name) ? changed.filter(other => other !== name) : [...changed, name];
    return { ...state, ChangedMembers: WithGroup(state.ChangedMembers, group, names) };
}

/** The keys of the areas that stay as they are in the game while the settings have the values. */
export function KeptAreas(settings: readonly IRandomizerSetting[], values: SettingValues): ReadonlySet<string> {
    return new Set(settings.flatMap(({ Name: name, KeptArea: area }) =>
        area !== null && values[name] === true ? [area] : []));
}

/**
 * Whether the switch of the member is disabled: with the whole group, whose setting is then among the disabled ones, or
 * alone as an area that stays as it is in the game.
 */
export function IsMemberDisabled(settings: readonly IRandomizerSetting[], values: SettingValues,
    disabled: ReadonlySet<string>, group: string, name: string): boolean {
    return disabled.has(group) || KeptAreas(settings, values).has(name);
}