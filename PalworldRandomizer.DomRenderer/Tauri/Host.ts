import { getCurrentWebview } from "@tauri-apps/api/webview";
import { getCurrentWindow } from "@tauri-apps/api/window";
import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import { ShowEnd, ShowFailedStart } from "./AppEnd.ts";
import { StartAppPage } from "./AppPage.ts";
import { AppProcess } from "./AppProcess.ts";
import { DataFolder } from "./DataFolder.ts";
import { EarlyEndError } from "./EarlyEndError.ts";
import { LogError, LogPhase } from "./HostLog.ts";
import { AnswerHost, PageHidden } from "./HostWatch.ts";
import { HostWindow } from "./HostWindow.ts";
import { Message } from "./Message.ts";
import { NewDotNetSetup } from "./NewDotNetSetup.ts";
import { AskForKeys } from "./PageKeys.ts";
import { PageTexts } from "./PageTexts.ts";
import { PageView } from "./PageView.ts";
import { PageZoom } from "./PageZoom.ts";
import { ProgramFile } from "./ProgramFile.ts";
import { ShowSnapLayouts } from "./SnapLayouts.ts";
import { StartProgram } from "./StartProgram.ts";
import { UpdateDotNet } from "./UpdateDotNet.ts";
import { SetUpWindow } from "./WindowSetup.ts";

/** Draws the UI beside the splash of the host and then puts it over the splash. */
async function CoverSplash(dotNet: IDotNetSetup, frame: HostWindow, view: PageView): Promise<void> {
    await Promise.all([view.StepAside(), StartAppPage(dotNet, frame)]);
    await view.Cover();
}

/**
 * Shows the UI. From then on the page answers the host, also after an error, because the page can still show that. A
 * hidden page answers before its UI shows, which can take until the user restores the window.
 */
async function ShowUI(dotNet: IDotNetSetup, frame: HostWindow, view: PageView): Promise<void> {
    const shown = CoverSplash(dotNet, frame, view);

    try {
        await Promise.race([shown, PageHidden()]);
    } finally {
        await AnswerHost(LogError);
        LogPhase("PageAnswered");
    }

    await shown;
}

/**
 * Shows the UI. The app's process, which would take processor time from the UI, and what the window needs only once the
 * user can reach it follow. Logs an error of the start and shows it to the user, as it shows that the process ended by
 * itself.
 */
async function Run(): Promise<void> {
    const dotNet = NewDotNetSetup();
    const file = new ProgramFile(new DataFolder(), name => fetch(name), LogError);
    const app = new AppProcess(dotNet, file, candidate => StartProgram(candidate, LogError, () => {
        LogPhase("AppAnswered");
    }));
    const window = getCurrentWindow();
    const webView = getCurrentWebview();
    const view = new PageView(webView, window);
    const frame = new HostWindow(window, LogError);
    const message = new Message(view, frame, PageTexts, LogError);

    /** Tells the user that the app did not start. Logs the error unless StartProgram did. */
    function ShowFailure(error: unknown): void {
        if (!(error instanceof EarlyEndError)) {
            LogError(error);
        }

        ShowFailedStart(message, error);
    }

    LogPhase("PageOpened", 0);
    app.Ended.then(end => {
        ShowEnd(message, end);
    }).catch(ShowFailure);

    try {
        await ShowUI(dotNet, frame, view);
        LogPhase("UIShown");
        new PageZoom(webView, document).Attach(LogError);
        AskForKeys(webView, window, LogError);
        await Promise.all([app.Start(), view.Attach(), SetUpWindow(window), UpdateDotNet(app),
            ShowSnapLayouts(window, LogError).catch(LogError)]);
    } catch (error: unknown) {
        ShowFailure(error);
    }
}

await Run();