import { getCurrentWebview } from "@tauri-apps/api/webview";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { ShowEnd } from "./AppEnd.ts";
import { StartAppPage } from "./AppPage.ts";
import { AppProcess } from "./AppProcess.ts";
import { LogError, LogPhase } from "./HostLog.ts";
import { AnswerHost } from "./HostWatch.ts";
import { HostWindow } from "./HostWindow.ts";
import { Message } from "./Message.ts";
import { NewDotNetSetup } from "./NewDotNetSetup.ts";
import { PageView } from "./PageView.ts";
import { PageZoom } from "./PageZoom.ts";
import { ShowSnapLayouts } from "./SnapLayouts.ts";
import { StartProgram } from "./StartProgram.ts";
import { UpdateDotNet } from "./UpdateDotNet.ts";
import { SetUpWindow } from "./WindowSetup.ts";

/** Adds the text of the error to the error log. */
function Fail(error: unknown): void {
    LogError(ErrorText(error));
}

/**
 * Draws the UI beside the splash of the host and then puts it over the splash. From then on the page answers the host,
 * also after an error, because the page can still show that.
 */
async function ShowUI(app: AppProcess, frame: HostWindow, view: PageView): Promise<void> {
    try {
        await Promise.all([view.StepAside(), StartAppPage(app, frame)]);
        await view.Cover();
    } finally {
        await AnswerHost(Fail);
    }
}

/**
 * Shows the UI. The app's process, which would take processor time from the UI, and what the window needs only once the
 * user can reach it follow. Logs an error of the start and shows it to the user, as it shows that the process ended by
 * itself.
 */
async function Run(): Promise<void> {
    const app = new AppProcess(NewDotNetSetup(), StartProgram);
    const window = getCurrentWindow();
    const webView = getCurrentWebview();
    const view = new PageView(webView, window);
    const frame = new HostWindow(window, Fail);
    const message = new Message(view, frame);

    /** Logs the error and tells the user that the app did not start. */
    function ShowFailure(error: unknown): void {
        Fail(error);
        message.Show("Palworld Randomizer did not start", ErrorText(error));
    }

    LogPhase("PageOpened", 0);
    app.Ended.then(end => {
        ShowEnd(message, end);
    }).catch(ShowFailure);

    try {
        await ShowUI(app, frame, view);
        LogPhase("UIShown");
        new PageZoom(webView, document).Attach(Fail);
        await Promise.all([app.Start(), view.Attach(), SetUpWindow(window), UpdateDotNet(app),
            ShowSnapLayouts(window, Fail).catch(Fail)]);
    } catch (error: unknown) {
        ShowFailure(error);
    }
}

await Run();