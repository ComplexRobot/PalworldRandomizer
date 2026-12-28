import type { SwitchState } from "../Shared/SwitchState.ts";
import { WithGroup } from "./ChangedMembers.ts";
import { DisabledSettings } from "./DisabledSettings.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import { IsMemberOn, KeptAreas } from "./MemberRules.ts";
import type { SettingValues } from "./SettingValues.ts";

/**
 * Whether members of the group are on and whether some are off. An area that stays as it is in the game does not count.
 * While no game is loaded, whose members are null here, the switch and the changed members tell it. In a loaded game, a
 * changed member that the group lacks does not count, and a group without members has the state of its switch.
 */
function StatesIn(settings: readonly IRandomizerSetting[], state: IRandomizerState, members: GroupMembers | null,
    group: string): ReadonlySet<boolean> {
    const isOn = state.Values[group] === true;
    const kept = KeptAreas(settings, state.Values);
    const changed = new Set(state.ChangedMembers[group]);
    const names = members === null ? [...changed] : members.get(group) ?? [];
    const states = names.filter(name => !kept.has(name)).map(name => IsMemberOn(isOn, changed, name));
    return new Set(members === null || states.length === 0 ? [isOn, ...states] : states);
}

/** What the switch of the group shows, whose members the loaded game gives, or null while none is loaded. */
export function GroupStateOf(settings: readonly IRandomizerSetting[], state: IRandomizerState,
    members: GroupMembers | null, group: string): SwitchState {
    const states = StatesIn(settings, state, members, group);

    if (states.size > 1) {
        return "Mixed";
    }

    return states.has(true) ? "On" : "Off";
}

/** The values by which the conditions of the settings go, in which a group is on while one of its members is. */
function CountedValues(settings: readonly IRandomizerSetting[], state: IRandomizerState,
    members: GroupMembers | null): SettingValues {
    const groups = settings.filter(setting => setting.MemberKind !== null)
        .map(({ Name: group }) => [group, StatesIn(settings, state, members, group).has(true)] as const);
    return { ...state.Values, ...Object.fromEntries(groups) };
}

/** The internal names of the settings that have no effect now, as DisabledSettings finds them by these values. */
export function DisabledNow(settings: readonly IRandomizerSetting[], state: IRandomizerState,
    members: GroupMembers | null): ReadonlySet<string> {
    return DisabledSettings(settings, CountedValues(settings, state, members));
}

/** The settings with the switch of the group turned, while each of these members of it keeps its own state. */
function WithSwitchTurned(state: IRandomizerState, group: string, names: readonly string[]): IRandomizerState {
    const changed = new Set(state.ChangedMembers[group]);
    return {
        ...state,
        Values: { ...state.Values, [group]: state.Values[group] !== true },
        ChangedMembers: WithGroup(state.ChangedMembers, group, names.filter(name => !changed.has(name))),
    };
}

/**
 * The settings with the switch of each group turned whose members all have the other state, so that a member that an
 * update adds to the game follows them. Only an area that does not count can then still be a changed member of it.
 */
export function SettledGroups(settings: readonly IRandomizerSetting[], state: IRandomizerState,
    members: GroupMembers | null): IRandomizerState {
    return Object.keys(state.ChangedMembers)
        .filter(group => !StatesIn(settings, state, members, group).has(state.Values[group] === true))
        .reduce((settled, group) => WithSwitchTurned(settled, group, members?.get(group) ?? []), state);
}