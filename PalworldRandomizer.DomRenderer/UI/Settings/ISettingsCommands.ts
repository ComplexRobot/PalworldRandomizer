import type { IDateSettings } from "../Dates/IDateSettings.ts";
import type { FollowedState } from "../Shared/FollowedState.ts";
import type { ISettings } from "./ISettings.ts";

/** The settings of the app, as components follow them, and what the user can change in them. */
export interface ISettingsCommands {
    /** The settings, which only the commands change. */
    readonly State: FollowedState<ISettings>;

    /** Chooses the language of the code. Throws for a language that is not listed, and then changes nothing. */
    ChooseLanguage(code: string): void;

    /** Notes the version of the game from which the app loaded the game data. Does nothing for the noted one. */
    NoteGameVersion(version: string): void;

    /**
     * Chooses the settings about dates and times. Throws for a date format for file names that is not good, and then
     * changes nothing.
     */
    ChooseDates(chosen: Partial<IDateSettings>): void;
}