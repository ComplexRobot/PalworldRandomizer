import { error, info } from "@tauri-apps/plugin-log";

/** The phases of the start that end in the page. The last one ends with the first line of the app's program. */
export type PagePhase = "PageOpened" | "UIShown" | "AppAnswered";

/** Writes why the host wrote no line to the console of the web view. */
function WriteToConsole(failure: unknown): void {
    console.error(failure);
}

/**
 * Writes the phase of the start to the standard output of the host, with the time at which it ended, in milliseconds
 * since 1970.
 */
export function LogPhase(phase: PagePhase, time = performance.now()): void {
    info(`Phase ${phase} ${String(Math.round(performance.timeOrigin + time))}`).catch(WriteToConsole);
}

/** Writes the text of an error to the standard output of the host. */
export function LogError(text: string): void {
    error(text).catch(WriteToConsole);
}