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

/** The key of session storage under which the page counts its reloads. */
const _reloadCountKey = "isolationReloads";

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

/** Shows the text in place of the heading of the splash screen and logs it as a warning. */
function ShowProblem(text: string): void {
    const heading = document.querySelector(".splash h2");

    if (heading !== null) {
        heading.textContent = text;
    }

    console.warn(text);
}

/** Whether the container's service worker becomes active within the seconds. Clears its timer either way. */
async function BecomesActive(container: ServiceWorkerContainer, seconds: number): Promise<boolean> {
    let timer: number | undefined;
    const timedOut = new Promise<boolean>(resolve => {
        timer = setTimeout(() => {
            resolve(false);
        }, seconds * _millisecondsPerSecond);
    });

    try {
        return await Promise.race([container.ready.then(() => true), timedOut]);
    } finally {
        clearTimeout(timer);
    }
}

/** Registers the service worker and waits until it controls the page. Throws when it is not active in time. */
async function RegisterIsolationWorker(container: ServiceWorkerContainer): Promise<void> {
    await container.register(_isolationWorkerUrl);

    if (!await BecomesActive(container, _activationSeconds)) {
        throw new Error(`no active service worker after ${String(_activationSeconds)} s`);
    }

    if (container.controller === null) {
        await new Promise<void>(resolve => {
            container.addEventListener("controllerchange", () => {
                resolve();
            }, { once: true });
        });
    }
}

/** Makes the page cross-origin isolated through the service worker and reloads it, or shows why it cannot. */
async function ReloadIsolated(): Promise<void> {
    const reloads = Number(sessionStorage.getItem(_reloadCountKey) ?? "0");

    if (!("serviceWorker" in navigator)) {
        ShowProblem("This browser does not allow service workers here, and the app needs one to run.");
        return;
    }

    if (reloads >= _maximumReloads) {
        ShowProblem(`The page reloaded ${String(reloads)} times and is still not cross-origin isolated.`);
        return;
    }

    try {
        await RegisterIsolationWorker(navigator.serviceWorker);
    } catch (error) {
        ShowProblem(`The service worker the app needs did not start: ${String(error)}`);
        return;
    }

    sessionStorage.setItem(_reloadCountKey, String(reloads + 1));
    location.reload();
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

/** Shows the UI, whose errors go to the queue. */
async function ShowUI(errors: ITextQueue): Promise<void> {
    const { StartUI: start } = await import("./renderer/UI/StartUI.js");
    await start({
        BuildKind: "Browser",
        Window: null,
        DotNet: null,

        /** Adds the text to the queue. */
        ReportError(text) {
            errors.Add(text);
        },
    });
}

/**
 * Starts the .NET runtime and runs the app's main assembly with the address of the page as its argument. The app asks
 * for each error of the queue, so that this page's thread never calls the app and never waits for it.
 */
async function RunDotnet(errors: ITextQueue): Promise<void> {
    const { dotnet } = await import("./_framework/dotnet.js");
    const runtime = await dotnet
        .withDiagnosticTracing(false)
        .withApplicationArgumentsFromQuery()
        .withConfig({ pthreadPoolInitialSize: _threadPoolSize })
        .create();
    const calls: IHostCalls = { NextError: () => errors.Next() };
    runtime.setModuleImports(_hostModule, calls);
    await runtime.runMain(runtime.getConfig().mainAssemblyName, [location.href]);
}

/**
 * Shows the UI and starts .NET beside it, neither of which waits for the other, when the page is cross-origin isolated,
 * which .NET needs. Makes the page cross-origin isolated otherwise.
 */
async function Start(): Promise<void> {
    if (!crossOriginIsolated) {
        await ReloadIsolated();
        return;
    }

    sessionStorage.removeItem(_reloadCountKey);
    const errors = NewTextQueue();
    await Promise.all([ShowUI(errors), RunDotnet(errors)]);
}

await Start();