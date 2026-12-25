/** Whether the error is the one with which a browser refuses its storage or the rules of a style sheet to the page. */
export function IsSecurityError(error: unknown): boolean {
    return error instanceof DOMException && error.name === "SecurityError";
}