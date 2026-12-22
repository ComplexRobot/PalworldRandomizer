import { getCurrentWebview } from "@tauri-apps/api/webview";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { ShowEnd } from "./AppEnd.ts";
import { StartAppPage } from "./AppPage.ts";
import { AppCommand, AppProcess } from "./AppProcess.ts";
import { LogPhase } from "./HostLog.ts";
import { HostWindow } from "./HostWindow.ts";
import { Message } from "./Message.ts";
import { PageView } from "./PageView.ts";
import { SetUpWindow } from "./WindowSetup.ts";

/**
 * Draws the UI beside the splash of the host and then puts it over the splash. The app's process, which would take
 * processor time from the UI, and what the window needs only once the user can reach it follow. Hands the app each
 * error of the start before it throws it again, and shows it to the user, as it shows why the process ended by itself.
 */
async function Run(): Promise<void> {
    const app = new AppProcess(AppCommand());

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
        await Promise.all([view.StepAside(), StartAppPage(app, frame)]);
        await view.Cover();
        LogPhase("UIShown");
        await Promise.all([app.Start(), view.Attach(), SetUpWindow(window)]);
    } catch (error: unknown) {
        Fail(error);
        message.Show("Palworld Randomizer did not start", ErrorText(error));
        throw error;
    }
}

await Run();