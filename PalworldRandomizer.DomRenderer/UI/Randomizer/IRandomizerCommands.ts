import type { FollowedState } from "../Shared/FollowedState.ts";
import type { IRandomizerState } from "./IRandomizerState.ts";
import type { SettingValue } from "./SettingValue.ts";

/** The settings of the randomizer, as components follow them, and what the user can change in them. */
export interface IRandomizerCommands {
    /** The settings, which only the commands change. */
    readonly State: FollowedState<IRandomizerState>;

    /**
     * Gives the setting of the name the value, and other settings those that then fit. Does nothing when the setting
     * has the value already.
     */
    ChangeValue(name: string, value: SettingValue): void;

    /**
     * Chooses whether each start brings back the saved values. Turning that on saves all present values. While it is
     * off, each start has the default ones.
     */
    ChooseAutoRestore(isOn: boolean): void;
}