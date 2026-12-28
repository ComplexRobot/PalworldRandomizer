import type { Texts } from "../Texts/Texts.ts";
import type { SettingValue } from "./SettingValue.ts";
import type { SettingValues } from "./SettingValues.ts";

/** What the rows of the settings show, and where their changes go. */
export interface IRandomizerView {
    /** The present value of each setting. */
    readonly Values: SettingValues;

    /** The internal names of the settings that have no effect now. */
    readonly Disabled: ReadonlySet<string>;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes the new value that the user gave the setting of the name. */
    readonly OnChange: (name: string, value: SettingValue) => void;
}