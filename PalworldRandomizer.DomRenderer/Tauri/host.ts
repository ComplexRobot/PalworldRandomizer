import { getCurrentWebview } from "@tauri-apps/api/webview";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { fetch } from "@tauri-apps/plugin-http";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { ShowEnd } from "./AppEnd.ts";
import { StartAppPage } from "./AppPage.ts";
import { AppProcess } from "./AppProcess.ts";
import { DataFolder } from "./DataFolder.ts";
import { DotNetFolders } from "./DotNetFolders.ts";
import { DotNetServer } from "./DotNetServer.ts";
import { DotNetSetup } from "./DotNetSetup.ts";
import { DotNetSystem } from "./DotNetSystem.ts";
import { DotNetUpdate } from "./DotNetUpdate.ts";
import { LogError, LogPhase } from "./HostLog.ts";
import { HostWindow } from "./HostWindow.ts";
import type { IAppProcess } from "./IAppProcess.js";
import { Message } from "./Message.ts";
import { PageView } from "./PageView.ts";
import { StartProgram } from "./StartProgram.ts";
import { SetUpWindow } from "./WindowSetup.ts";

/** Asks a server for the file at the address. Follows no redirect, which could lead away from Microsoft's server. */
function FetchDirectly(address: string, options: RequestInit): Promise<Response> {
    return fetch(address, { ...options, maxRedirections: 0 });
}

/** Installs a newer patch of .NET for the next start when the app's process runs on a .NET that the app installed. */
async function UpdateDotNet(app: IAppProcess, update: DotNetUpdate): Promise<void> {
    if (await app.RunsOnOwnDotNet()) {
        await update.Run();
    }
}

/**
 * Draws the UI beside the splash of the host and then puts it over the splash. The app's process, which would take
 * processor time from the UI, and what the window needs only once the user can reach it follow. Hands the app each
 * error of the start before it throws it again, and shows it to the user, as it shows why the process ended by itself.
 * When the process finds no .NET, the app installs it and starts the process again, while the user can use the UI. It
 * keeps a .NET that it installed up to date.
 */
async function Run(): Promise<void> {
    const folders = new DotNetFolders(new DataFolder());
    const server = new DotNetServer(FetchDirectly, DotNetSystem().RuntimeId);
    const dotNet = new DotNetSetup(folders, server, LogError);
    const app = new AppProcess(dotNet.Candidates(), StartProgram);

    /** Hands the app's process the text of the error, which it adds to the error log. */
    function Fail(error: unknown): void {
        app.ReportError(ErrorText(error));
    }

    const window = getCurrentWindow();
    const view = new PageView(getCurrentWebview(), window);
    const frame = new HostWindow(window, Fail);
    const message = new Message(view, frame);
    LogPhase("PageOpened", 0);

    try {
        await Promise.all([view.StepAside(), StartAppPage(app, frame, dotNet)]);
        await view.Cover();
        LogPhase("UIShown");
        const update = new DotNetUpdate(folders, server, LogError);
        const ended = app.Run().then(end => {
            ShowEnd(message, end);
        });
        await Promise.all([ended, view.Attach(), SetUpWindow(window), UpdateDotNet(app, update)]);
    } catch (error: unknown) {
        Fail(error);
        message.Show("Palworld Randomizer did not start", ErrorText(error));
        throw error;
    }
}

await Run();