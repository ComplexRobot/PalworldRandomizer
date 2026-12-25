import { ErrorText } from "../Renderer/ErrorText.ts";
import type { IUIHost } from "../UI/Host/IUIHost.js";
import { BrowserErrorLog } from "./BrowserErrorLog.ts";
import { ForgetReloads, ReloadIsolated } from "./PageIsolation.ts";

/** The number of Web Workers that the .NET runtime starts for its threads before the app runs. */
const _threadPoolSize = 16;

/** Shows the UI, which takes over the watch of the log for errors that no code of the page handles. */
async function ShowUI(errors: BrowserErrorLog, dotNet: IUIHost["DotNet"]): Promise<void> {
    const { StartUI: start } = await import("./Assets/UI/StartUI.js");
    errors.EndWatch();
    await start({
        Window: null,
        DotNet: dotNet,
        Settings: null,

        /** Adds the text to the error log. */
        ReportError(text) {
            errors.Add(text);
        },
    });
}

/** Starts the .NET runtime and runs the app's main assembly. */
async function RunDotnet(): Promise<void> {
    const { dotnet } = await import("./_framework/dotnet.js");
    const runtime = await dotnet
        .withDiagnosticTracing(false)
        .withConfig({ pthreadPoolInitialSize: _threadPoolSize })
        .create();
    await runtime.runMain();
}

/**
 * Shows the UI and starts .NET once the splash has closed or the start of the UI has failed, so that no file of .NET
 * loads before those of the UI. Reports the error of each start as one that no code of the page handles.
 */
async function StartWithDotNet(errors: BrowserErrorLog): Promise<void> {
    await ShowUI(errors, null).catch(reportError);
    await RunDotnet().catch(reportError);
}

/** Shows the UI alone, which tells the user that .NET does not run. Tells the console and the log why it does not. */
async function StartWithoutDotNet(errors: BrowserErrorLog, reason: unknown): Promise<void> {
    console.warn(`The page is not cross-origin isolated, which .NET needs: ${String(reason)}`);
    errors.Add(ErrorText(reason));
    await ShowUI(errors, "Blocked");
}

/**
 * Starts the app when the page is cross-origin isolated, which .NET needs. Otherwise reloads the page to make it so,
 * or starts the app without .NET when the browser does not let it.
 */
async function Start(): Promise<void> {
    const errors = new BrowserErrorLog(window);
    errors.Watch();

    if (crossOriginIsolated) {
        ForgetReloads();
        await StartWithDotNet(errors);
        return;
    }

    try {
        await ReloadIsolated();
    } catch (error: unknown) {
        await StartWithoutDotNet(errors, error);
    }
}

await Start();