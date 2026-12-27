import type { IGameFilesCommands } from "../GameFiles/IGameFilesCommands.ts";
import type { ILanguage } from "../Languages/ILanguage.ts";
import type { ILicensesCommands } from "../Licenses/ILicensesCommands.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";

/** What the pages of all tabs show and change together. */
export interface IPageServices {
    /** The licenses of everything of others that the app ships. */
    readonly Licenses: ILicensesCommands;

    /** The settings of the app. */
    readonly Settings: ISettingsCommands;

    /** The languages that the user can choose, in their order. */
    readonly Languages: readonly ILanguage[];

    /** The game files, or null when the host offers none. */
    readonly GameFiles: IGameFilesCommands | null;
}