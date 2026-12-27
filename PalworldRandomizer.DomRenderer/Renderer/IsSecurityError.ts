import { HasErrorName } from "./HasErrorName.ts";

/** Whether the error is the one with which a browser refuses its storage to the page. */
export function IsSecurityError(error: unknown): boolean {
    return HasErrorName(error, "SecurityError");
}