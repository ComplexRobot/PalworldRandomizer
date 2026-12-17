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

/** Shows the text in place of the heading of the splash screen and logs it as a warning. */
function ShowProblem(text: string): void {
    const heading = document.querySelector(".avalonia-splash h2");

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

/** Starts the .NET runtime and runs the app's main assembly with the address of the page as its argument. */
async function RunDotnet(): Promise<void> {
    const { dotnet } = await import("./_framework/dotnet.js");
    const runtime = await dotnet
        .withDiagnosticTracing(false)
        .withApplicationArgumentsFromQuery()
        .withConfig({ pthreadPoolInitialSize: _threadPoolSize })
        .create();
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