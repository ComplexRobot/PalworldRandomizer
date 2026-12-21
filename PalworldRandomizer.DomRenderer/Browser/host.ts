import type * as entryModule from "./renderer/Renderer/StartRenderer.js";

/** The calls of this script that the app's [JSImport] methods make. */
interface IHostCalls {
    /** Starts the renderer with the app's calls that take a report, answer a query and log an error of the renderer. */
    Start(send: (message: string) => void, ask: (message: string) => string, fail: (text: string) => void): void;

    /** Applies the update in the text of an update message, and settles once it did. */
    Apply(message: string): Promise<void>;
}

/** The most times the page reloads to become cross-origin isolated before it gives up. */
const _maximumReloads = 3;

/** The key of session storage under which the page counts its reloads. */
const _reloadCountKey = "isolationReloads";

/** The address of the service worker that makes the page cross-origin isolated, relative to the page. */
const _isolationWorkerUrl = "./isolation-sw.js";

/** The seconds the page waits for the service worker to become active. */
const _activationSeconds = 15;

/** The milliseconds in a second. */
const _millisecondsPerSecond = 1000;

/** The number of Web Workers that the .NET runtime starts for its threads before the app runs. */
const _threadPoolSize = 16;

/**
 * The mode of the .NET runtime that lets this page's thread call C# and wait for the answer, as the renderer's queries
 * need, and throws on a blocking wait inside such a call.
 */
const _threadBlockingMode = "ThrowWhenBlockingWait";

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

/** The text of an error for the app's error log: its stack where it has one, and otherwise its text. */
function ErrorText(error: unknown): string {
    return error instanceof Error ? error.stack ?? String(error) : String(error);
}

/**
 * The calls of this script that the app makes: the start of the renderer in this page, whose errors the app logs, and
 * the update that the started renderer applies. The update returns a promise, which lets the app's thread go on before
 * it runs, so that the app may hand one over inside a call that this page's thread made to it.
 */
function HostCalls(start: typeof entryModule.StartRenderer): IHostCalls {
    let apply: ReturnType<typeof entryModule.StartRenderer> | undefined;
    return {
        Start(send, ask, fail) {
            apply = start(document, {
                Send: send,
                Ask: ask,
                Fail(error) {
                    fail(ErrorText(error));
                },
            });
        },
        Apply(message) {
            if (apply === undefined) {
                return Promise.reject(new Error("The app applied an update before it started the renderer."));
            }

            apply(message);
            return Promise.resolve();
        },
    };
}

/**
 * Starts the .NET runtime, gives the app the calls of this script with the renderer's start and runs the app's main
 * assembly with the address of the page as its argument.
 */
async function RunDotnet(): Promise<void> {
    const { dotnet } = await import("./_framework/dotnet.js");
    const renderer = await import("./renderer/Renderer/StartRenderer.js");
    const runtime = await dotnet
        .withDiagnosticTracing(false)
        .withApplicationArgumentsFromQuery()
        .withConfig({ pthreadPoolInitialSize: _threadPoolSize, jsThreadBlockingMode: _threadBlockingMode })
        .create();
    runtime.setModuleImports(_hostModule, HostCalls(renderer.StartRenderer));
    await runtime.runMain(runtime.getConfig().mainAssemblyName, [location.href]);
}

/** Starts the app when the page is cross-origin isolated, and otherwise makes it so. */
async function Start(): Promise<void> {
    if (!crossOriginIsolated) {
        await ReloadIsolated();
        return;
    }

    sessionStorage.removeItem(_reloadCountKey);
    await RunDotnet();
}

await Start();