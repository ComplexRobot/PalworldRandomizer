/** Whether the error is the one with which a browser refuses its storage to the page. */
export function IsSecurityError(error: unknown): boolean {
    return error instanceof DOMException && error.name === "SecurityError";
}