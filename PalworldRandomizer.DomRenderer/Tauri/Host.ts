import { getCurrentWebview } from "@tauri-apps/api/webview";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { ErrorMessage } from "../Renderer/ErrorMessage.ts";
import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import type { IToastCommands } from "../UI/Toasts/IToastCommands.ts";
import { ShowEnd, ShowFailedStart, ShowProgramFault } from "./AppEnd.ts";
import { StartAppPage } from "./AppPage.ts";
import { AppProcess } from "./AppProcess.ts";
import { FileDrags } from "./FileDrags.ts";
import { LogError, LogPhase } from "./HostLog.ts";
import { AnswerHost, PageHidden } from "./HostWatch.ts";
import { HostWindow } from "./HostWindow.ts";
import { Message } from "./Message.ts";
import { NewDotNetSetup } from "./NewDotNetSetup.ts";
import { AskForKeys } from "./PageKeys.ts";
import { PageTexts } from "./PageTexts.ts";
import { PageView } from "./PageView.ts";
import { PageZoom } from "./PageZoom.ts";
import { ProgramEndError } from "./ProgramEndError.ts";
import { ProgramFile } from "./ProgramFile.ts";
import { ShowSnapLayouts } from "./SnapLayouts.ts";
import { StartProgram } from "./StartProgram.ts";
import { UpdateDotNet } from "./UpdateDotNet.ts";
import { SetUpWindow } from "./WindowSetup.ts";

/** Draws the UI beside the splash of the host and then puts it over the splash. */
async function CoverSplash(dotNet: IDotNetSetup, frame: HostWindow, view: PageView,
    drags: FileDrags): Promise<IToastCommands> {
    const [, toasts] = await Promise.all([view.StepAside(), StartAppPage(dotNet, frame, drags)]);
    await view.Cover();
    return toasts;
}

/**
 * Shows the UI. From then on the page answers the host, also after an error, because the page can still show that. A
 * hidden page answers before its UI shows, which can take until the user restores the window.
 */
async function ShowUI(dotNet: IDotNetSetup, frame: HostWindow, view: PageView,
    drags: FileDrags): Promise<IToastCommands> {
    const shown = CoverSplash(dotNet, frame, view, drags);

    try {
        await Promise.race([shown, PageHidden()]);
    } finally {
        await AnswerHost(LogError);
        LogPhase("PageAnswered");
    }

    return shown;
}

/**
 * Shows the UI. The app's process, which would take processor time from the UI, and what the window needs only once the
 * user can reach it follow. Logs an error of the start and shows it to the user, as it shows that the process ended by
 * itself: in a toast once the UI shows, and in a message that ends the app before.
 */
async function Run(): Promise<void> {
    const dotNet = NewDotNetSetup();
    const app = new AppProcess(dotNet, new ProgramFile(), candidate => StartProgram(candidate, LogError, () => {
        LogPhase("AppAnswered");
    }));
    const window = getCurrentWindow();
    const webView = getCurrentWebview();
    const view = new PageView(webView, window);
    const frame = new HostWindow(window, LogError);
    const zoom = new PageZoom(webView, document);
    const drags = new FileDrags(webView, () => zoom.Scale, LogError);
    const message = new Message(view, frame, PageTexts, LogError);
    let toasts: IToastCommands | null = null;

    /** Tells the user that the app or its process did not start or ended. Logs the error unless StartProgram did. */
    function ShowFailure(error: unknown): void {
        if (toasts === null) {
            LogError(error);
            ShowFailedStart(message, error);
        } else if (error instanceof ProgramEndError) {
            ShowEnd(toasts, error.End);
        } else {
            LogError(error);
            ShowProgramFault(toasts, () => ErrorMessage(error));
        }
    }

    LogPhase("PageOpened", 0);
    app.Ended.then(end => {
        ShowFailure(new ProgramEndError(end));
    }).catch(ShowFailure);

    try {
        toasts = await ShowUI(dotNet, frame, view, drags);
        LogPhase("UIShown");
        zoom.Attach(LogError);
        AskForKeys(webView, window, LogError);
        // The UI logs an error that reaches the window and shows it in a toast.
        await Promise.all([app.Start(), view.Attach().catch(reportError), SetUpWindow(window).catch(reportError),
            UpdateDotNet(app), ShowSnapLayouts(window, LogError).catch(LogError)]);
    } catch (error: unknown) {
        ShowFailure(error);
    }
}

await Run();