import { type SwitchState, SwitchStateOf } from "../Shared/SwitchState.ts";
import { WithGroup } from "./ChangedMembers.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import { IsMemberOn, KeptAreas } from "./MemberRules.ts";

/** What the one switch for all members that show tells and does. */
interface IShownSwitch {
    /** Whether these members are on. */
    readonly State: SwitchState;

    /** Whether a click turns them on, or else off. */
    readonly TurnsOn: boolean;

    /** The members that a click changes, by their groups. */
    readonly Changing: GroupMembers;
}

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
    /** The states that occur among the members, true for on. */
    function StatesAmong(members: GroupMembers): ReadonlySet<boolean> {
        return new Set([true, false].filter(isOn => MembersWith(members, settings, state, isOn).size > 0));
    }

    const usable = new Map([...shown].filter(([group]) => !disabled.has(group)));
    const usableStates = StatesAmong(usable);
    const shownState = SwitchStateOf(usableStates.size > 0 ? usableStates : StatesAmong(shown));
    const turnsOn = shownState !== "On";
    return { State: shownState, TurnsOn: turnsOn, Changing: ChangingMembers(usable, settings, state, turnsOn) };
}

/** The settings after the user turned these members on or off. */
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