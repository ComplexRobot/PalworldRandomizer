import { getCurrentWebview } from "@tauri-apps/api/webview";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { ShowEnd } from "./AppEnd.ts";
import { StartAppPage } from "./AppPage.ts";
import { AppProcess } from "./AppProcess.ts";
import { LogPhase } from "./HostLog.ts";
import { AnswerHost } from "./HostWatch.ts";
import { HostWindow } from "./HostWindow.ts";
import { Message } from "./Message.ts";
import { NewDotNetSetup } from "./NewDotNetSetup.ts";
import { PageView } from "./PageView.ts";
import { ShowSnapLayouts } from "./SnapLayouts.ts";
import { StartProgram } from "./StartProgram.ts";
import { UpdateDotNet } from "./UpdateDotNet.ts";
import { SetUpWindow } from "./WindowSetup.ts";

/**
 * Draws the UI beside the splash of the host and then puts it over the splash. From then on the page answers the host,
 * also after an error, because the page can still show that. Hands fail each error of an answer.
 */
async function ShowUI(app: AppProcess, frame: HostWindow, view: PageView,
    fail: (error: unknown) => void): Promise<void> {
    try {
        await Promise.all([view.StepAside(), StartAppPage(app, frame)]);
        await view.Cover();
    } finally {
        await AnswerHost(fail);
    }
}

/**
 * Shows the UI. The app's process, which would take processor time from the UI, and what the window needs only once the
 * user can reach it follow. Hands the app each error of the start before it throws it again, and shows it to the user,
 * as it shows why the process ended by itself.
 */
async function Run(): Promise<void> {
    const app = new AppProcess(NewDotNetSetup(), StartProgram);

    /** Hands the app's process the text of the error, which it adds to the error log. */
    function Fail(error: unknown): void {
        app.ReportError(ErrorText(error));
    }

    const window = getCurrentWindow();
    const view = new PageView(getCurrentWebview(), window);
    const frame = new HostWindow(window, Fail);
    const message = new Message(view, frame);
    LogPhase("PageOpened", 0);
    app.Ended.then(end => {
        ShowEnd(message, end);
    }).catch(Fail);

    try {
        await ShowUI(app, frame, view, Fail);
        LogPhase("UIShown");
        await Promise.all([app.Start(), view.Attach(), SetUpWindow(window), UpdateDotNet(app),
            ShowSnapLayouts(window, Fail).catch(Fail)]);
    } catch (error: unknown) {
        Fail(error);
        message.Show("Palworld Randomizer did not start", ErrorText(error));
        throw error;
    }
}

await Run();