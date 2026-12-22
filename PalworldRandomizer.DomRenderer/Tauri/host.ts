import { getCurrentWebview } from "@tauri-apps/api/webview";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { ShowEnd } from "./AppEnd.ts";
import { AppCommand, AppProcess } from "./AppProcess.ts";
import { LogPhase } from "./HostLog.ts";
import { HostWindow } from "./HostWindow.ts";
import { Message } from "./Message.ts";
import { PageView } from "./PageView.ts";
import { SetUpWindow } from "./WindowSetup.ts";

/**
 * Starts the app's process, puts the page beside the splash of the host and loads the rest of the page meanwhile,
 * which is a script of its own. Then starts that rest. Hands the app each error of the start before it throws it again,
 * and shows it to the user, as it shows why the process ended by itself.
 */
async function Run(): Promise<void> {
    const app = new AppProcess(AppCommand());
    /** Hands the app the error, which logs it. */
    const fail = (error: unknown): void => {
        app.ReportError(ErrorText(error));
    };
    const window = getCurrentWindow();
    const view = new PageView(getCurrentWebview(), window);
    const frame = new HostWindow(window, fail);
    const message = new Message(view, frame);
    LogPhase("PageOpened", 0);
    const aside = view.StepAside();
    Promise.all([app.Ended, aside]).then(([end]) => {
        ShowEnd(message, end);
    }).catch(fail);

    try {
        const [page] = await Promise.all([import("./AppPage.js"), aside, SetUpWindow(window), app.Started()]);
        await page.StartAppPage(app, view, frame);
    } catch (error: unknown) {
        fail(error);
        message.Show("Palworld Randomizer did not start", ErrorText(error));
        throw error;
    }
}

await Run();