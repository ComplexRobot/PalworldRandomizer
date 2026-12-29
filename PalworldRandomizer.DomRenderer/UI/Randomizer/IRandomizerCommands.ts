import type { IGameLists } from "../Host/IGameLists.js";
import type { FollowedState } from "../Shared/FollowedState.ts";
import type { GroupMembers } from "./GroupMembers.ts";
import type { IMemberChoice } from "./IMemberChoice.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { SettingValue } from "./SettingValue.ts";

/** The settings of the randomizer, as components follow them, and what the user can change in them. */
export interface IRandomizerCommands {
    /** The settings, which only the commands change. */
    readonly State: FollowedState<IRandomizerState>;

    /** The areas and the characters of the loaded game in the order of the page, or null while none is loaded. */
    readonly Lists: FollowedState<IGameLists | null>;

    /** The members of each group in the loaded game, or null while none is loaded. */
    readonly Members: FollowedState<GroupMembers | null>;

    /** Takes the lists of the loaded game, or null once it is no longer loaded. This changes no setting. */
    UseGameLists(lists: IGameLists | null): void;

    /**
     * Gives the setting of the name the value, and other settings those that then fit. All members of a group take the
     * value of its setting. Does nothing when the setting and its members have the value already.
     */
    ChangeValue(name: string, value: SettingValue): void;

    /** Turns all members of the group off when all of them are on, and on otherwise. */
    SwitchGroup(group: string): void;

    /**
     * Turns the member of a group on or off alone. Once all members of the group have the same state, its setting takes
     * it. Throws for a member that the group does not have in the loaded game, and then changes nothing.
     */
    ChangeMember(choice: IMemberChoice): void;

    /**
     * Turns the members of each group on or off at once, as a call for each of them would. Throws for a member that its
     * group does not have in the loaded game, and then changes nothing.
     */
    ChangeMembers(members: GroupMembers, isOn: boolean): void;

    /**
     * Chooses whether each start brings back the saved values. Turning that on saves all present values. While it is
     * off, each start has the default ones.
     */
    ChooseAutoRestore(isOn: boolean): void;
}