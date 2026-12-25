import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { SettingsName } from "../UI/Settings/SettingsName.ts";
import { StartUI } from "../UI/StartUI.tsx";
import type { IToastCommands } from "../UI/Toasts/IToastCommands.ts";
import { DraftedFile } from "./DraftedFile.ts";
import { LogError } from "./HostLog.ts";
import { SettingsFile } from "./SettingsFile.ts";

/** Cancels the context menu, which the web view shows itself and no app window does. */
function CancelContextMenu(): void {
    document.addEventListener("contextmenu", event => {
        event.preventDefault();
    });
}

/** Draws the UI, which controls the window, shows the installation of .NET and logs each error of the page. */
export async function StartAppPage(dotNet: IDotNetSetup, frame: IHostWindow): Promise<IToastCommands> {
    CancelContextMenu();
    return StartUI({
        Window: frame,
        DotNet: dotNet,
        Settings: new SettingsFile(new DraftedFile("Config", SettingsName), LogError),
        ReportError: LogError,
    });
}