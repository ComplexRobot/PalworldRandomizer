import type { IDateSettings } from "../Dates/IDateSettings.ts";

/** The settings of the app that it saves. */
export interface ISettings extends IDateSettings {
    /** The code of the chosen language, as the language list gives it. */
    readonly Language: string;

    /** The version of the game from which the app loaded the game data last, or empty when it never did. */
    readonly GameVersion: string;
}