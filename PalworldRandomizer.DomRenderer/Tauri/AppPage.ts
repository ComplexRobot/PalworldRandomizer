import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { ClosePopUps } from "../UI/PopUps/ClosePopUps.ts";
import { SettingsName } from "../UI/Settings/SettingsName.ts";
import { CancelContextMenus } from "../UI/Shared/ContextMenus.ts";
import { StartUI } from "../UI/StartUI.tsx";
import type { IToastCommands } from "../UI/Toasts/IToastCommands.ts";
import { DraftedFile } from "./DraftedFile.ts";
import { LogError } from "./HostLog.ts";
import { SettingsFile } from "./SettingsFile.ts";

/**
 * Draws the UI, which controls the window, shows the installation of .NET and logs each error of the page. A change of
 * the size of the window closes each open list and menu, because the page gets no press on an edge of the window, and
 * on Windows none on the maximize button.
 */
export async function StartAppPage(dotNet: IDotNetSetup, frame: IHostWindow): Promise<IToastCommands> {
    CancelContextMenus(document);
    window.addEventListener("resize", ClosePopUps);
    return StartUI({
        Window: frame,
        DotNet: dotNet,
        DotNetStart: null,
        Settings: new SettingsFile(new DraftedFile("Config", SettingsName), LogError),
        GameFiles: null,
        GameData: null,
        ReportError: LogError,
    });
}