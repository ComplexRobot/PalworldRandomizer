import { MillisecondsPerSecond } from "../Renderer/MillisecondsPerSecond.ts";
import type { DotNetObstacle } from "../UI/Host/DotNetObstacle.js";
import { IsolationError } from "./IsolationError.ts";

/** The most times the page reloads to become cross-origin isolated before it gives up. */
const _maximumReloads = 3;

/** The address of the service worker that makes the page cross-origin isolated, relative to the page. */
const _isolationWorkerUrl = "./IsolationWorker.js";

/** The seconds the page waits for an active service worker. Firefox can freeze for over 15 while the disk is busy. */
const _activationSeconds = 60;

/**
 * The names of the errors with which a browser that blocks the storage refuses the service worker. Chromium throws the
 * second one.
 */
const _refusals: readonly string[] = ["SecurityError", "NotSupportedError"];

/**
 * Registers the service worker and waits until it is active. Throws when the browser refuses it and when it is not
 * active in time.
 */
async function StartIsolationWorker(container: ServiceWorkerContainer): Promise<void> {
    const { promise: timedOut, reject: timeOut } = Promise.withResolvers<never>();
    const timer = setTimeout(() => {
        timeOut(new IsolationError("WorkerLate", `no active service worker after ${String(_activationSeconds)} s`));
    }, _activationSeconds * MillisecondsPerSecond);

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

/** Forgets how many times the page reloaded itself, so that the next reload counts as the first. */
export function ForgetReloads(): void {
    history.replaceState(null, "");
}

/**
 * Starts the service worker and reloads the page, which the worker then makes cross-origin isolated. The active worker
 * controls the reloaded page, also when it does not control this one, as after a hard reload. Throws when the browser
 * does not start the worker, and when the page reloaded too often.
 */
export async function ReloadIsolated(): Promise<void> {
    if (!("serviceWorker" in navigator)) {
        throw new IsolationError("NotIsolated", "This browser does not allow service workers here.");
    }

    const reloads = ReloadCount();

    if (reloads >= _maximumReloads) {
        ForgetReloads();
        throw new IsolationError("NotIsolated",
            `The page reloaded ${String(reloads)} times and is still not cross-origin isolated.`);
    }

    await StartIsolationWorker(navigator.serviceWorker);
    history.replaceState(reloads + 1, "");
    Reload();
}

/** Why the page runs without .NET after the error of ReloadIsolated. */
export function ObstacleOf(error: unknown): DotNetObstacle {
    if (error instanceof IsolationError) {
        return error.Obstacle;
    }

    return error instanceof DOMException && _refusals.includes(error.name) ? "Blocked" : "WorkerFailed";
}