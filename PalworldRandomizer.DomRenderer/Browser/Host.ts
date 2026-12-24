import type { IUIHost } from "../UI/Host/IUIHost.js";

/** The calls of this script that the app's [JSImport] methods make. */
interface IHostCalls {
    /** Gives the text of the next error that the page met, once it met one. */
    NextError(): Promise<string>;
}

/** Texts that the page adds without waiting and that the app takes one by one, in the same order. */
interface ITextQueue {
    /** Adds the text after the others. */
    Add(text: string): void;

    /** Takes the first text, once the queue holds one. */
    Next(): Promise<string>;
}

/** The most times the page reloads to become cross-origin isolated before it gives up. */
const _maximumReloads = 3;

/** The address of the service worker that makes the page cross-origin isolated, relative to the page. */
const _isolationWorkerUrl = "./IsolationWorker.js";

/** The seconds the page waits for the service worker to become active. */
const _activationSeconds = 15;

/** The milliseconds in a second. */
const _millisecondsPerSecond = 1000;

/** The number of Web Workers that the .NET runtime starts for its threads before the app runs. */
const _threadPoolSize = 16;

/** The name of the module under which the app's [JSImport] methods find the calls of this script. */
const _hostModule = "host";

/**
 * Registers the service worker and waits until it is active. Throws when the browser refuses it and when it is not
 * active in time.
 */
async function StartIsolationWorker(container: ServiceWorkerContainer): Promise<void> {
    const { promise: timedOut, reject: timeOut } = Promise.withResolvers<never>();
    const timer = setTimeout(() => {
        timeOut(new Error(`no active service worker after ${String(_activationSeconds)} s`));
    }, _activationSeconds * _millisecondsPerSecond);

    try {
        await Promise.race([container.register(_isolationWorkerUrl).then(() => container.ready), timedOut]);
    } finally {
        clearTimeout(timer);
    }
}

/**
 * Reloads the page, now and each time that the browser brings this document back. Chromium keeps the document in its
 * back/forward cache when the reload gives an isolated one, and shows it again when the user reloads that one. Chrome
 * drops a reload that starts during the event, so the timer starts it after the event.
 */
function Reload(): void {
    addEventListener("pageshow", event => {
        if (event.persisted) {
            setTimeout(() => {
                location.reload();
            });
        }
    });
    location.reload();
}

/** The times that the page reloaded itself in a row. The entry of the page in the browser's history keeps them. */
function ReloadCount(): number {
    const state: unknown = history.state;
    return typeof state === "number" ? state : 0;
}

/**
 * Starts the service worker and reloads the page, which the worker then makes cross-origin isolated. The active worker
 * controls the reloaded page, also when it does not control this one, as after a hard reload. Throws when the browser
 * does not start the worker, and when the page reloaded too often.
 */
async function ReloadIsolated(): Promise<void> {
    if (!("serviceWorker" in navigator)) {
        throw new Error("This browser does not allow service workers here.");
    }

    const reloads = ReloadCount();

    if (reloads >= _maximumReloads) {
        history.replaceState(null, "");
        throw new Error(`The page reloaded ${String(reloads)} times and is still not cross-origin isolated.`);
    }

    await StartIsolationWorker(navigator.serviceWorker);
    history.replaceState(reloads + 1, "");
    Reload();
}

/** Makes an empty queue of texts on a stream, which keeps each text until the app reads it. */
function NewTextQueue(): ITextQueue {
    let controller: ReadableStreamDefaultController<string> | undefined;
    const reader = new ReadableStream<string>({
        /** Keeps the controller, through which the queue adds its texts to the stream. */
        start(streamController) {
            controller = streamController;
        },
    }).getReader();
    return {
        /** Adds the text to the stream. */
        Add(text) {
            controller?.enqueue(text);
        },

        /** Reads the first text from the stream. Throws when the stream ended. */
        async Next() {
            const result = await reader.read();

            if (result.done) {
                throw new Error("The stream of texts for the app ended.");
            }

            return result.value;
        },
    };
}

/** Shows the UI with what the browser supplies to it. */
async function ShowUI(host: Pick<IUIHost, "DotNet" | "ReportError">): Promise<void> {
    const { StartUI: start } = await import("./Assets/UI/StartUI.js");
    await start({ ...host, Window: null, Settings: null });
}

/**
 * Starts the .NET runtime and runs the app's main assembly. The app asks for each error of the queue, so that this
 * page's thread never calls the app and never waits for it.
 */
async function RunDotnet(errors: ITextQueue): Promise<void> {
    const { dotnet } = await import("./_framework/dotnet.js");
    const runtime = await dotnet
        .withDiagnosticTracing(false)
        .withConfig({ pthreadPoolInitialSize: _threadPoolSize })
        .create();
    const calls: IHostCalls = { NextError: () => errors.Next() };
    runtime.setModuleImports(_hostModule, calls);
    await runtime.runMain();
}

/** Shows the UI and starts .NET beside it, neither of which waits for the other. */
async function StartWithDotNet(): Promise<void> {
    const errors = NewTextQueue();
    await Promise.all([ShowUI({
        DotNet: null,

        /** Adds the text to the queue. */
        ReportError(text) {
            errors.Add(text);
        },
    }), RunDotnet(errors)]);
}

/** Shows the UI alone, which tells the user that .NET does not run, and writes why it does not to the console. */
async function StartWithoutDotNet(reason: unknown): Promise<void> {
    console.warn(`The page is not cross-origin isolated, which .NET needs: ${String(reason)}`);
    await ShowUI({
        DotNet: "Blocked",

        /** Writes the text to the console. */
        ReportError(text) {
            console.error(text);
        },
    });
}

/**
 * Starts the app when the page is cross-origin isolated, which .NET needs. Otherwise reloads the page to make it so,
 * or starts the app without .NET when the browser does not let it.
 */
async function Start(): Promise<void> {
    if (crossOriginIsolated) {
        history.replaceState(null, "");
        await StartWithDotNet();
        return;
    }

    try {
        await ReloadIsolated();
    } catch (error: unknown) {
        await StartWithoutDotNet(error);
    }
}

await Start();