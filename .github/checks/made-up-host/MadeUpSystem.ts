/**
 * Where the made-up host pretends to run. Chromium alone remembers a file for the next visit, and Firefox alone does
 * not tell a file that is gone from one that it may not read.
 */
export type MadeUpSystem = "Windows" | "Linux" | "Mac" | "Chromium" | "Firefox" | "Safari";

/** Whether the host is that of the desktop app and not that of the browser version. */
export function IsDesktop(system: MadeUpSystem): boolean {
    return system === "Windows" || system === "Linux" || system === "Mac";
}