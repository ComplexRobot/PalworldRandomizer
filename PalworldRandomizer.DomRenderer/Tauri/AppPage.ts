import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import { StartUI } from "../UI/StartUI.tsx";
import { LogPhase } from "./HostLog.ts";
import type { IAppProcess } from "./IAppProcess.js";
import type { IPageView } from "./IPageView.js";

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

/** Draws the UI with the window and then puts it over the splash of the host. Hands the app each error of the page. */
export async function StartAppPage(app: IAppProcess, view: IPageView, frame: IHostWindow): Promise<void> {
    CancelBrowserActions();
    await StartUI({
        BuildKind: "Desktop",
        Window: frame,
        ReportError(text) {
            app.ReportError(text);
        },
    });
    await view.Cover();
    LogPhase("UIShown");
}