import { ErrorText } from "../Renderer/ErrorText.ts";
import { ShowEnd } from "./AppEnd.ts";
import { AppProcess } from "./AppProcess.ts";
import { HostWindow } from "./HostWindow.ts";
import { ShowMessage } from "./Message.ts";
import { OpenPage } from "./StartLog.ts";

/**
 * Starts the app's process once the page shows its splash, and then loads and starts the rest of the page, which is a
 * script of its own so that the splash does not wait for it. Shows the user each error of the start, and why the
 * process ended by itself.
 */
async function Run(): Promise<void> {
    await OpenPage();
    const window = new HostWindow();
    const app = new AppProcess();
    void app.Ended.then(end => {
        ShowEnd(window, end);
    });

    try {
        await app.Started();
        const page = await import("./AppPage.js");
        await page.StartAppPage(app, window);
    } catch (error: unknown) {
        app.Send("Error", ErrorText(error));
        ShowMessage(window, "Palworld Randomizer did not start", ErrorText(error));
        throw error;
    }
}

await Run();