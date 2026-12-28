import type { IRandomizerSetting } from "./IRandomizerSetting.ts";

/** A row of the page with its settings, whose controls stand side by side. */
export interface IRandomizerRow {
    /** The internal name of the first setting, by which the language files name the row. */
    readonly Name: string;

    /** The group of options to which the row belongs, or null for a row that is no option. */
    readonly Group: string | null;

    /** The settings from left to right. */
    readonly Settings: readonly IRandomizerSetting[];
}