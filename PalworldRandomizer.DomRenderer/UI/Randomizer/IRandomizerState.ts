import type { SettingValues } from "./SettingValues.ts";

/** The settings of the randomizer as the page shows them. */
export interface IRandomizerState {
    /** Whether a start brings back the saved values and not the default ones. */
    readonly AutoRestore: boolean;

    /** The present value of each setting. */
    readonly Values: SettingValues;
}