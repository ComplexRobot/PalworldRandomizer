/**
 * Why the browser version runs without .NET: the browser refused the service worker that .NET needs, the worker was not
 * active in time, the browser could not load or start its script, or the page cannot be cross-origin isolated, because
 * the browser offers it no service workers or its reloads did not help.
 */
export type DotNetObstacle = "Blocked" | "WorkerLate" | "WorkerFailed" | "NotIsolated";