import { getCurrentWindow } from "@tauri-apps/api/window";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { ShowEnd } from "./AppEnd.ts";
import { AppCommand, AppProcess } from "./AppProcess.ts";
import { HostWindow } from "./HostWindow.ts";
import { ShowMessage } from "./Message.ts";
import { OpenPage } from "./PageOpening.ts";

/**
 * Starts the app's process and shows the page with its splash meanwhile. Then loads and starts the rest of the page,
 * which is a script of its own so that the splash does not wait for it. Hands the app each error of the start before it
 * throws it again, and shows it to the user, as it shows why the process ended by itself.
 */
async function Run(): Promise<void> {
    const app = new AppProcess(AppCommand());
    /** Hands the app the error, which logs it. */
    const fail = (error: unknown): void => {
        app.Send("Error", ErrorText(error));
    };
    const host = new HostWindow(getCurrentWindow(), fail);
    app.Ended.then(end => {
        ShowEnd(host, end);
    }).catch(fail);

    try {
        await OpenPage(host);
        const [page] = await Promise.all([import("./AppPage.js"), app.Started()]);
        await page.StartAppPage(app, host);
    } catch (error: unknown) {
        fail(error);
        ShowMessage(host, "Palworld Randomizer did not start", ErrorText(error));
        throw error;
    }
}

await Run();