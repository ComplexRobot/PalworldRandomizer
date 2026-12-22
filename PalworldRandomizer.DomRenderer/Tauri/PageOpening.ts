import { NextFrame } from "../Renderer/Splash.ts";
import type { IHostWindow } from "./DesktopHost.ts";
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
 * Shows the window once the pictures that the page opens with loaded, so that it never shows without them. A hidden
 * page draws no frame. Logs when the page opened, and then that it shows, once it drew the next frame.
 */
export async function OpenPage(host: IHostWindow): Promise<void> {
    LogPhase("PageOpened", 0);
    await Promise.all(Array.from(document.images).filter(image => !image.complete).map(Loaded));
    host.Show();
    await NextFrame(window);
    LogPhase("PageShown");
}