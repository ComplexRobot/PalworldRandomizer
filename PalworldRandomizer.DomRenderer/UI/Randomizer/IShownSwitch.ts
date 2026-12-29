import type { SwitchState } from "../Shared/SwitchState.ts";
import type { GroupMembers } from "./GroupMembers.ts";

/** What the one switch for all members that show tells and does. */
export interface IShownSwitch {
    /** Whether these members are on. */
    readonly State: SwitchState;

    /** Whether a click turns them on, or else off. */
    readonly TurnsOn: boolean;

    /** The members that a click changes, by their groups. */
    readonly Changing: GroupMembers;
}