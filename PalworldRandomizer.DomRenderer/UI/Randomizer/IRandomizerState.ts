import type { ChangedMembers } from "./ChangedMembers.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The settings of the randomizer as the page shows them. */
export interface IRandomizerState {
    /** Whether a start brings back the saved values and not the default ones. */
    readonly AutoRestore: boolean;

    /** The present value of each setting. */
    readonly Values: SettingValues;

    /** The areas and characters that the user turned on or off alone. */
    readonly ChangedMembers: ChangedMembers;
}