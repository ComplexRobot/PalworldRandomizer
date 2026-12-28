import type { DotNetObstacle } from "./DotNetObstacle.js";
import type { IDotNetSetup } from "./IDotNetSetup.js";
import type { IDotNetStart } from "./IDotNetStart.js";
import type { IFileDrags } from "./IFileDrags.js";
import type { IGameData } from "./IGameData.js";
import type { IGameFiles } from "./IGameFiles.js";
import type { IHostWindow } from "./IHostWindow.js";
import type { IIconFiles } from "./IIconFiles.js";
import type { ISettingsStorage } from "./ISettingsStorage.js";

/** What a host supplies to the UI. */
export interface IUIHost {
    /** The window, or null where the browser draws the window itself. */
    readonly Window: IHostWindow | null;

    /**
     * The installation of .NET, null where the host brings .NET along, or why .NET does not run although the host
     * brings it along.
     */
    readonly DotNet: IDotNetSetup | DotNetObstacle | null;

    /** The start of .NET in the page, or null where .NET runs outside the page or DotNet says why it does not run. */
    readonly DotNetStart: IDotNetStart | null;

    /** The settings of the user, or null where the web page keeps them in its own storage. */
    readonly Settings: ISettingsStorage | null;

    /** The settings of the randomizer, or null where the web page keeps them in its own storage. */
    readonly RandomizerSettings: ISettingsStorage | null;

    /** The settings of the randomizer that version 2.x kept, or null where the host cannot read its file. */
    readonly ReleasedSettings: Pick<ISettingsStorage, "Read"> | null;

    /** The choice of the game files, or null where the host does not offer it. */
    readonly GameFiles: IGameFiles | null;

    /** The files that the user drags to the boxes of the game files, or null where the host does not offer that. */
    readonly FileDrags: IFileDrags | null;

    /** The test and the loading of the game files, or null where the host does not offer them. */
    readonly GameData: IGameData | null;

    /** The icons of the game that .NET saved. */
    readonly Icons: IIconFiles;

    /** Logs the text of an error that the page met, whether code of the page handled it or not. */
    ReportError(text: string): void;
}