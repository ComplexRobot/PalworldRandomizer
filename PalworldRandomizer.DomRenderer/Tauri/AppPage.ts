import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { StartUI } from "../UI/StartUI.tsx";
import type { IAppProcess } from "./IAppProcess.js";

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

/** Draws the UI, which controls the window, shows the installation of .NET and hands the app each error of the page. */
export async function StartAppPage(app: IAppProcess, frame: IHostWindow, dotNet: IDotNetSetup): Promise<void> {
    CancelBrowserActions();
    await StartUI({
        BuildKind: "Desktop",
        Window: frame,
        DotNet: dotNet,

        /** Hands the app's process the text, which it adds to the error log. */
        ReportError(text) {
            app.ReportError(text);
        },
    });
}