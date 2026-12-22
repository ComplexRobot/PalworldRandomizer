import { getCurrentWindow } from "@tauri-apps/api/window";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { ShowEnd } from "./AppEnd.ts";
import { AppCommand, AppProcess } from "./AppProcess.ts";
import { HostWindow } from "./HostWindow.ts";
import { ShowMessage } from "./Message.ts";
import { OpenPage } from "./PageOpening.ts";

/**
 * Starts the app's process once the page shows its splash, and then loads and starts the rest of the page, which is a
 * script of its own so that the splash does not wait for it. Hands the app each error of the start before it throws it
 * again, and shows it to the user, as it shows why the process ended by itself.
 */
async function Run(): Promise<void> {
    await OpenPage();
    const app = new AppProcess(AppCommand());
    /** Hands the app the error, which logs it. */
    const fail = (error: unknown): void => {
        app.Send("Error", ErrorText(error));
    };
    const window = new HostWindow(getCurrentWindow(), fail);
    app.Ended.then(end => {
        ShowEnd(window, end);
    }).catch(fail);

    try {
        await app.Started();
        const page = await import("./AppPage.js");
        await page.StartAppPage(app, window);
    } catch (error: unknown) {
        fail(error);
        ShowMessage(window, "Palworld Randomizer did not start", ErrorText(error));
        throw error;
    }
}

await Run();