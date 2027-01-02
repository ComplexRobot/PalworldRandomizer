/** The systems of the desktop app. */
export const DesktopSystems = ["Windows", "Linux", "Mac"] as const;

/** The browsers of the browser version. */
export const Browsers = ["Chromium", "Firefox", "Safari"] as const;

/**
 * Where the made-up host pretends to run. Chromium alone remembers a file for the next visit, and Firefox alone does
 * not tell a file that is gone from one that it may not read.
 */
export type MadeUpSystem = (typeof Browsers)[number] | (typeof DesktopSystems)[number];

/** Every system. */
export const EverySystem: readonly MadeUpSystem[] = [...DesktopSystems, ...Browsers];

/** Whether the host is that of the desktop app and not that of the browser version. */
export function IsDesktop(system: MadeUpSystem): boolean {
    return DesktopSystems.some(desktop => desktop === system);
}