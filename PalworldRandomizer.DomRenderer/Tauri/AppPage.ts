import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { SettingsName } from "../UI/Settings/SettingsName.ts";
import { StartUI } from "../UI/StartUI.tsx";
import { DraftedFile } from "./DraftedFile.ts";
import { LogError } from "./HostLog.ts";
import type { IAppProcess } from "./IAppProcess.js";
import { SettingsFile } from "./SettingsFile.ts";

/** The keys that reload the page in WebView2. */
const _reloadKeys: readonly string[] = ["F5", "BrowserRefresh"];

/** The letter key that reloads the page in WebView2 with Control. */
const _reloadLetter = "r";

/** Whether the key press reloads the page, which would lose what the user did in it. */
function ReloadsPage(event: KeyboardEvent): boolean {
    return _reloadKeys.includes(event.key) || (event.ctrlKey && event.key.toLowerCase() === _reloadLetter);
}

/** Cancels what the web view does itself that no app window does: its context menu and the reload of the page. */
function CancelBrowserActions(): void {
    document.addEventListener("contextmenu", event => {
        event.preventDefault();
    });
    document.addEventListener("keydown", event => {
        if (ReloadsPage(event)) {
            event.preventDefault();
        }
    });
}

/** Draws the UI, which controls the window, shows the installation of .NET and logs each error of the page. */
export async function StartAppPage(app: IAppProcess, frame: IHostWindow): Promise<void> {
    CancelBrowserActions();
    await StartUI({
        Window: frame,
        DotNet: app.DotNet,
        Settings: new SettingsFile(new DraftedFile("Config", SettingsName)),
        ReportError: LogError,
    });
}