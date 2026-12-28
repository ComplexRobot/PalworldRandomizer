import { ErrorText } from "../Renderer/ErrorText.ts";
import { FailStart } from "../Renderer/Splash.ts";
import type { IGameData } from "../UI/Host/IGameData.js";
import type { IUIHost } from "../UI/Host/IUIHost.js";
import type { IToastCommands } from "../UI/Toasts/IToastCommands.ts";
import { BrowserErrorLog } from "./BrowserErrorLog.ts";
import { BrowserGameFiles } from "./BrowserGameFiles.ts";
import { TakeDotNetErrors } from "./DotNetErrors.ts";
import { WatchFileDrags } from "./FileDrags.ts";
import { IconStore } from "./IconStore.ts";
import { KeptHandles } from "./KeptHandles.ts";
import { PageDotNet } from "./PageDotNet.ts";
import { OfferPageFunctions } from "./PageFunctions.ts";
import { ForgetReloads, ObstacleOf, ReloadIsolated } from "./PageIsolation.ts";
import { ShowRefusals } from "./RefusalToast.ts";

/** The number of Web Workers that the .NET runtime starts for its threads before the app runs. */
const _threadPoolSize = 16;

/** What the UI gets of .NET and of what .NET saved. */
type DotNetParts = Pick<IUIHost, "DotNet" | "DotNetStart" | "GameData" | "Icons">;

/**
 * Shows the UI, which takes over the watch of the log for errors that no code of the page handles, and returns its
 * toasts. When the UI does not start, as without one of its files, the splash tells the user so, and the error is
 * thrown.
 */
async function ShowUI(errors: BrowserErrorLog, dotNet: DotNetParts): Promise<IToastCommands> {
    try {
        const { StartUI: start, PageTexts: texts } = await import("./Assets/UI/StartUI.js");
        errors.EndWatch();
        const files = new BrowserGameFiles(window, new KeptHandles(window), texts);
        const toasts = await start({
            Window: null,
            ...dotNet,
            Settings: null,
            RandomizerSettings: null,
            ReleasedSettings: null,
            GameFiles: files,
            FileDrags: {
                /** Hands the listener each step of a drag over the page. */
                Watch(changed) {
                    WatchFileDrags(document, changed);
                },
            },

            /** Adds the text to the error log. */
            ReportError(text) {
                errors.Add(text);
            },
        });
        ShowRefusals(files, toasts);
        return toasts;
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

/** Loads and starts the .NET runtime, which hands an error to end when it ends. */
async function StartRuntime(end: (error: Error) => void) {
    const { dotnet } = await import("./_framework/dotnet.js");
    return dotnet
        .withDiagnosticTracing(false)
        .withConfig({ pthreadPoolInitialSize: _threadPoolSize })
        .withModuleConfig({
            /**
             * Has .NET start only once every assembly is in its memory. By default, it starts after a few of them, and
             * the page then takes memory for the others outside the lock of the allocator. An assembly can thus end up
             * inside a block that a thread of .NET takes at the same moment, and .NET overwrites it.
             */
            onConfigLoaded({ resources }) {
                resources.coreAssembly.push(...resources.assembly.splice(0));
            },

            /** Changes how .NET loads its workers before it loads the first one. */
            preRun({ PThread: threads }) {
                threads.loadWasmModuleToWorker = WithoutLoadMessage(threads.loadWasmModuleToWorker);
            },

            /** Hands on the reason. */
            onAbort(reason) {
                end(new Error(`.NET ended by a fault: ${String(reason)}`));
            },

            /** Hands on the exit code. */
            onExit(code) {
                end(new Error(`.NET ended with the exit code ${String(code)}.`));
            },
        })
        .create();
}

/** The icons in the database of the page, which adds its errors to the log. */
function NewIconStore(errors: BrowserErrorLog): IconStore {
    return new IconStore(window, error => {
        errors.AddError(error);
    });
}

/**
 * Shows the UI and starts .NET once the splash has closed, so that no file of .NET loads before those of the UI. An
 * error of .NET until it takes the game files goes to the log, and the UI tells the user what to do in place of the
 * error. Without memory, .NET leaves such an error to the page, and its start never ends.
 */
async function StartWithDotNet(errors: BrowserErrorLog): Promise<void> {
    const dotNet = new PageDotNet(errors);

    /** Tells that .NET did not start. */
    function Fail(error: unknown): void {
        dotNet.Fail(error);
    }

    const icons = NewIconStore(errors);
    const gameData: IGameData = {
        /** Lets the store of the icons log its errors for the new loading. */
        Load(files, savedGameVersion, changed) {
            icons.NoteLoading();
            return dotNet.GameData.Load(files, savedGameVersion, changed);
        },
    };
    const endErrors = TakeDotNetErrors(window, Fail);
    const toasts = await ShowUI(errors,
        { DotNet: null, DotNetStart: dotNet.Start, GameData: gameData, Icons: icons });
    await StartRuntime(error => {
        dotNet.End(error);
    }).then(async runtime => {
        OfferPageFunctions(runtime, icons);
        await dotNet.Connect(runtime, toasts);
        endErrors();
    }).catch(Fail);
}

/** Shows the UI alone, and tells the user, the console and the log why .NET does not run. */
async function StartWithoutDotNet(errors: BrowserErrorLog, reason: unknown): Promise<void> {
    console.warn(`The page is not cross-origin isolated, which .NET needs: ${String(reason)}`);
    errors.AddError(reason);
    const dotNet = new PageDotNet(errors);
    dotNet.NoteStopped();
    await ShowUI(errors, {
        DotNet: ObstacleOf(reason), DotNetStart: null, GameData: dotNet.GameData, Icons: NewIconStore(errors),
    });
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