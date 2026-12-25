/**
 * Why the browser version runs without .NET: the browser refused the service worker that .NET needs, the worker was not
 * active in time, the browser could not load or start its script, or the page is still not cross-origin isolated after
 * its reloads.
 */
export type DotNetObstacle = "Blocked" | "WorkerLate" | "WorkerFailed" | "NotIsolated";