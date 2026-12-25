import { error as WriteError, info } from "@tauri-apps/plugin-log";
import { ErrorText } from "../Renderer/ErrorText.ts";

/**
 * The phases of the start that end in the page. PageAnswered ends with the first answer to the host, and AppAnswered
 * with the first line of the app's program.
 */
type PagePhase = "PageOpened" | "PageAnswered" | "UIShown" | "AppAnswered";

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

/** Adds the text of the error to the error log, as one entry with the time, and to the standard output of the host. */
export function LogError(error: unknown): void {
    WriteError(ErrorText(error)).catch(WriteToConsole);
}