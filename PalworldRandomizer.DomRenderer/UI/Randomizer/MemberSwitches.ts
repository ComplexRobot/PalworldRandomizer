import type { SwitchState } from "../Shared/SwitchState.ts";
import { WithGroup } from "./ChangedMembers.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { IShownSwitch } from "./IShownSwitch.ts";
import { IsMemberOn, KeptAreas } from "./MemberRules.ts";

/** Those of the members that are on, or those that are off. Neither has an area that stays as it is in the game. */
function MembersWith(members: GroupMembers, settings: readonly IRandomizerSetting[], state: IRandomizerState,
    isOn: boolean): GroupMembers {
    const kept = KeptAreas(settings, state.Values);
    return new Map(Array.from(members, ([group, names]) => {
        const changed = new Set(state.ChangedMembers[group]);
        const isGroupOn = state.Values[group] === true;
        return [group, names.filter(name => !kept.has(name) && IsMemberOn(isGroupOn, changed, name) === isOn)] as const;
    }).filter(([, names]) => names.length > 0));
}

/** The names of the members that are on. An area that stays as it is in the game is not, as its tile shows. */
export function MembersOn(members: GroupMembers, settings: readonly IRandomizerSetting[],
    state: IRandomizerState): ReadonlySet<string> {
    return new Set([...MembersWith(members, settings, state, true).values()].flat());
}

/** Those of the members that change when the user turns them all on, or all off. */
export function ChangingMembers(members: GroupMembers, settings: readonly IRandomizerSetting[],
    state: IRandomizerState, isOn: boolean): GroupMembers {
    return MembersWith(members, settings, state, !isOn);
}

/** The number of the members in all groups. */
export function CountOf(members: GroupMembers): number {
    return [...members.values()].reduce((count, names) => count + names.length, 0);
}

/**
 * The switch for the members that show, of which the disabled groups stay as they are. It turns all others on, or off
 * once all of them are on. When it can change none, it tells of the members that stay.
 */
export function ShownSwitchOf(shown: GroupMembers, disabled: ReadonlySet<string>,
    settings: readonly IRandomizerSetting[], state: IRandomizerState): IShownSwitch {
    /** Whether the members are on. */
    function StateOf(members: GroupMembers): SwitchState {
        const isAnyOn = MembersWith(members, settings, state, true).size > 0;
        const isAnyOff = MembersWith(members, settings, state, false).size > 0;

        if (isAnyOn && isAnyOff) {
            return "Mixed";
        }

        return isAnyOn ? "On" : "Off";
    }

    const usable = new Map([...shown].filter(([group]) => !disabled.has(group)));
    const canChange = [true, false].some(isOn => MembersWith(usable, settings, state, isOn).size > 0);
    const shownState = StateOf(canChange ? usable : shown);
    const turnsOn = shownState !== "On";
    return { State: shownState, TurnsOn: turnsOn, Changing: ChangingMembers(usable, settings, state, turnsOn) };
}

/** The settings after the user turned these members on or off, the same as after a choice for each of them. */
export function WithMembers(state: IRandomizerState, members: GroupMembers, isOn: boolean): IRandomizerState {
    return [...members].reduce((before, [group, names]) => {
        const present = before.ChangedMembers[group] ?? [];
        const changed = new Set(present);
        const turned = new Set(names);
        const next = (before.Values[group] === true) === isOn ? present.filter(name => !turned.has(name))
            : [...present, ...names.filter(name => !changed.has(name))];
        return { ...before, ChangedMembers: WithGroup(before.ChangedMembers, group, next) };
    }, state);
}