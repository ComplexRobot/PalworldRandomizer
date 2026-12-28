import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import type { IFileDrags } from "../UI/Host/IFileDrags.js";
import type { IGameData } from "../UI/Host/IGameData.js";
import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { PageTexts } from "../UI/Languages/PageTexts.ts";
import { ClosePopUps } from "../UI/PopUps/ClosePopUps.ts";
import { RandomizerSettingsName, ReleasedSettingsName } from "../UI/Randomizer/RandomizerFiles.ts";
import { SettingsName } from "../UI/Settings/SettingsName.ts";
import { CancelContextMenus } from "../UI/Shared/ContextMenus.ts";
import { StartUI } from "../UI/StartUI.tsx";
import type { IToastCommands } from "../UI/Toasts/IToastCommands.ts";
import { DraftedFile } from "./DraftedFile.ts";
import { GameFiles } from "./GameFiles.ts";
import { LogError } from "./HostLog.ts";
import { IconFiles } from "./IconFiles.ts";
import { KeptPaths } from "./KeptPaths.ts";
import { SettingsFile } from "./SettingsFile.ts";
import { SystemFiles } from "./SystemFiles.ts";

/** The file of the name in the folder with the settings of the app. */
function ConfigFile(name: string): DraftedFile {
    return new DraftedFile("Config", name);
}

/**
 * Draws the UI, which controls the window, shows the installation of .NET, lets the user choose the game files, also
 * with a drag, has .NET test and load them, reads the icons that .NET saved, and logs each error of the page. A change
 * of the size of the window closes each open list and menu, because the page gets no press on an edge of the window,
 * and on Windows none on the maximize button.
 */
export async function StartAppPage(dotNet: IDotNetSetup, frame: IHostWindow, drags: IFileDrags,
    gameData: IGameData): Promise<IToastCommands> {
    const settings = new SettingsFile(ConfigFile(SettingsName), LogError);
    CancelContextMenus(document);
    window.addEventListener("resize", ClosePopUps);
    return StartUI({
        Window: frame,
        DotNet: dotNet,
        DotNetStart: null,
        Settings: settings,
        RandomizerSettings: new SettingsFile(ConfigFile(RandomizerSettingsName), LogError),
        ReleasedSettings: ConfigFile(ReleasedSettingsName),
        GameFiles: new GameFiles(new SystemFiles(), new KeptPaths(settings), PageTexts),
        FileDrags: drags,
        GameData: gameData,
        Icons: new IconFiles(),
        ReportError: LogError,
    });
}