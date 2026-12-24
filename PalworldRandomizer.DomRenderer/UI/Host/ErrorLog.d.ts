import type { IUIHost } from "./IUIHost.js";

/** The part of a host that logs errors. */
export type ErrorLog = Pick<IUIHost, "ReportError">;