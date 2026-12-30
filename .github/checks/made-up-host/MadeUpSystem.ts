/**
 * Where the made-up host pretends to run. Firefox and Safari are one, because neither of them lets the page remember a
 * file, and the host asks for nothing else in which they differ.
 */
export type MadeUpSystem = "Windows" | "Linux" | "Mac" | "Chromium" | "OtherBrowser";

/** Whether the host is that of the desktop app and not that of the browser version. */
export function IsDesktop(system: MadeUpSystem): boolean {
    return system === "Windows" || system === "Linux" || system === "Mac";
}