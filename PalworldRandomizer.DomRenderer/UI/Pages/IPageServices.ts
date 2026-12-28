import type { IGameFilesCommands } from "../GameFiles/IGameFilesCommands.ts";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";
import type { IIconPictures } from "../Icons/IIconPictures.ts";
import type { ILanguage } from "../Languages/ILanguage.ts";
import type { ILicensesCommands } from "../Licenses/ILicensesCommands.ts";
import type { IRandomizerCommands } from "../Randomizer/IRandomizerCommands.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";

/** What the pages of all tabs show and change together. */
export interface IPageServices {
    /** The licenses of everything of others that the app ships. */
    readonly Licenses: ILicensesCommands;

    /** The settings of the app. */
    readonly Settings: ISettingsCommands;

    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;

    /** The languages that the user can choose, in their order. */
    readonly Languages: readonly ILanguage[];

    /** The game files, or null when the host offers none. */
    readonly GameFiles: IGameFilesCommands | null;

    /** The pictures of the game's icons. */
    readonly Icons: IIconPictures;

    /** The installation of .NET, or null where the host brings .NET along. */
    readonly DotNet: IDotNetSetup | null;
}