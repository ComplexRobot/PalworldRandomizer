// Starts .NET once the page is cross-origin isolated. Without the COOP and COEP headers from the server, the
// service worker in isolation-sw.js adds them: the first visit registers it, waits until it controls the page and
// reloads, at most three times.
const is_browser = typeof window != "undefined";
if (!is_browser) throw new Error(`Expected to be running in a browser`);

const maxReloads = 3;
const reloadKey = "isolationReloads";
const { colourMode } = { colourMode: "dark" };
const colourShade = colourMode;
const RELOAD_LIMIT = maxReloads;
const showProblem = (text) => {
    const splash = document.querySelector(".avalonia-splash h2");
    if (splash) splash.textContent = text;
    console.warn(text);
};
const stop = () => new Promise(() => { });

if (!globalThis.crossOriginIsolated) {
    const container = navigator.serviceWorker;
    const reloads = Number(sessionStorage.getItem(reloadKey) ?? 0);
    if (!container) {
        showProblem("This browser does not allow service workers here, and the app needs one to run.");
        await stop();
    }
    if (reloads >= maxReloads) {
        showProblem(`The page reloaded ${reloads} times and is still not cross-origin isolated.`);
        await stop();
    }
    try {
        await container.register("./isolation-sw.js");
        const ready = await Promise.race([container.ready, new Promise((r) => setTimeout(() => r(null), 15000))]);
        if (!ready) throw new Error("no active service worker after 15 s");
        if (!container.controller) {
            await new Promise((r) => container.addEventListener("controllerchange", r, { once: true }));
        }
    } catch (error) {
        showProblem(`The service worker the app needs did not start: ${error}`);
        await stop();
    }
    sessionStorage.setItem(reloadKey, String(reloads + 1));
    location.reload();
    await stop();
}
sessionStorage.removeItem(reloadKey);

const { dotnet } = await import("./_framework/dotnet.js");

const dotnetRuntime = await dotnet
    .withDiagnosticTracing(false)
    .withApplicationArgumentsFromQuery()
    .withConfig({ pthreadPoolInitialSize: 16 })
    .create();

const config = dotnetRuntime.getConfig();

await dotnetRuntime.runMain(config.mainAssemblyName, [globalThis.location.href]);
