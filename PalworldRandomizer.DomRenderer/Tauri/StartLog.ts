import { info } from "@tauri-apps/plugin-log";
import { NextFrame } from "../Renderer/Splash.ts";

/** The phases of the start that end in the page. */
type PagePhase = "PageOpened" | "PageShown" | "RendererStarted" | "FirstUpdateApplied" | "UIShown";

/** Settles once the picture or the style sheet of the element loaded, and rejects when it did not. */
export function Loaded(element: HTMLImageElement | HTMLLinkElement): Promise<void> {
    return new Promise((resolve, reject) => {
        element.addEventListener("load", () => {
            resolve();
        }, { once: true });
        element.addEventListener("error", () => {
            reject(new Error(`The page did not load ${element.outerHTML}.`));
        }, { once: true });
    });
}

/**
 * Writes the phase of the start to the standard output of the host, with the time at which it ended, in milliseconds
 * since 1970.
 */
export function EndPhase(phase: PagePhase, time = performance.now()): void {
    void info(`Phase ${phase} ${String(Math.round(performance.timeOrigin + time))}`);
}

/**
 * Writes when the page opened, and then that it shows what it opens with, once its pictures loaded and it drew the next
 * frame.
 */
export async function OpenPage(): Promise<void> {
    EndPhase("PageOpened", 0);
    await Promise.all(Array.from(document.images).filter(image => !image.complete).map(Loaded));
    await NextFrame(window);
    EndPhase("PageShown");
}