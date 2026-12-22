import { NextFrame } from "../Renderer/Splash.ts";
import { LogPhase } from "./HostLog.ts";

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
 * Logs when the page opened, and then that it shows what it opens with, once its pictures loaded and it drew the next
 * frame.
 */
export async function OpenPage(): Promise<void> {
    LogPhase("PageOpened", 0);
    await Promise.all(Array.from(document.images).filter(image => !image.complete).map(Loaded));
    await NextFrame(window);
    LogPhase("PageShown");
}