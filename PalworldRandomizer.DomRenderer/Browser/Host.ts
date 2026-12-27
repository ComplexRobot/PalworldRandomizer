import { ErrorText } from "../Renderer/ErrorText.ts";
import { FailStart } from "../Renderer/Splash.ts";
import type { IUIHost } from "../UI/Host/IUIHost.js";
import { BrowserErrorLog } from "./BrowserErrorLog.ts";
import { BrowserGameFiles } from "./BrowserGameFiles.ts";
import { StartFailureOf, TakeDotNetErrors } from "./DotNetErrors.ts";
import { DotNetStart } from "./DotNetStart.ts";
import { IconStore } from "./IconStore.ts";
import { KeptHandles } from "./KeptHandles.ts";
import { OfferPageFunctions } from "./PageFunctions.ts";
import { ForgetReloads, ObstacleOf, ReloadIsolated } from "./PageIsolation.ts";

/** The number of Web Workers that the .NET runtime starts for its threads before the app runs. */
const _threadPoolSize = 16;

/**
 * Shows the UI, which takes over the watch of the log for errors that no code of the page handles. When the UI does not
 * start, as without one of its files, the splash tells the user so, and the error is thrown.
 */
async function ShowUI(errors: BrowserErrorLog, dotNet: Pick<IUIHost, "DotNet" | "DotNetStart">): Promise<void> {
    try {
        const { StartUI: start } = await import("./Assets/UI/StartUI.js");
        errors.EndWatch();
        await start({
            Window: null,
            ...dotNet,
            Settings: null,
            GameFiles: new BrowserGameFiles(window, new KeptHandles(window)),
            GameData: null,

            /** Adds the text to the error log. */
            ReportError(text) {
                errors.Add(text);
            },
        });
    } catch (error: unknown) {
        FailStart(document, ErrorText(error));
        throw error;
    }
}

/**
 * Wraps the function that loads .NET in a new worker, so that the page does not post the load message of Emscripten.
 * The worker loads the module that .NET sends on another port, and a load message after that makes it load again and
 * fail.
 */
function WithoutLoadMessage(load: (worker: Worker) => Promise<Worker>): (worker: Worker) => Promise<Worker> {
    return worker => {
        worker.postMessage = () => {
            // The only message that load posts is the load message.
        };
        const loaded = load(worker);
        Reflect.deleteProperty(worker, "postMessage");
        return loaded;
    };
}

/** Loads and starts the .NET runtime. */
async function StartRuntime() {
    const { dotnet } = await import("./_framework/dotnet.js");
    return dotnet
        .withDiagnosticTracing(false)
        .withConfig({ pthreadPoolInitialSize: _threadPoolSize })
        .withModuleConfig({
            /** Changes how .NET loads its workers before it loads the first one. */
            preRun({ PThread: threads }) {
                threads.loadWasmModuleToWorker = WithoutLoadMessage(threads.loadWasmModuleToWorker);
            },
        })
        .create();
}

/**
 * Shows the UI and starts .NET once the splash has closed, so that no file of .NET loads before those of the UI. Then
 * runs the app's main assembly. An error of .NET before that goes to the log, and the UI tells the user what to do in
 * place of the error. Without memory, .NET leaves such an error to the page, and its start never ends.
 */
async function StartWithDotNet(errors: BrowserErrorLog): Promise<void> {
    const start = new DotNetStart();

    /** Logs the error and tells the UI why .NET did not start. */
    function Fail(error: unknown): void {
        errors.Add(ErrorText(error));
        start.Fail(StartFailureOf(error));
    }

    const icons = new IconStore(window, error => {
        errors.Add(ErrorText(error));
    });
    const endErrors = TakeDotNetErrors(window, Fail);
    await ShowUI(errors, { DotNet: null, DotNetStart: start });
    await StartRuntime().then(async runtime => {
        endErrors();
        OfferPageFunctions(runtime, icons);
        start.Run();
        await runtime.runMain();
    }, Fail);
}

/** Shows the UI alone, and tells the user, the console and the log why .NET does not run. */
async function StartWithoutDotNet(errors: BrowserErrorLog, reason: unknown): Promise<void> {
    console.warn(`The page is not cross-origin isolated, which .NET needs: ${String(reason)}`);
    errors.Add(ErrorText(reason));
    await ShowUI(errors, { DotNet: ObstacleOf(reason), DotNetStart: null });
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

await Start().catch(reportError);