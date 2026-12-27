import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { ErrorLog } from "../Host/ErrorLog.js";

/** Hands the log the text of the error. */
export function LogError(log: ErrorLog, error: unknown): void {
    log.ReportError(ErrorText(error));
}