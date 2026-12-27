/**
 * Why .NET takes no requests: "Waiting" while it is still to come, or "Stopped" when it cannot run, did not start or
 * ended.
 */
export type DotNetAbsence = "Waiting" | "Stopped";