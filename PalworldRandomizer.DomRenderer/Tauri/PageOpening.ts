import { NextFrame } from "../Renderer/Splash.ts";
import { LogPhase } from "./HostLog.ts";
import type { IPageView } from "./Services.ts";

/** Settles once the picture loaded, and rejects when it did not. */
function Loaded(picture: HTMLImageElement): Promise<void> {
    return new Promise((resolve, reject) => {
        picture.addEventListener("load", () => {
            resolve();
        }, { once: true });
        picture.addEventListener("error", () => {
            reject(new Error(`The page did not load ${picture.outerHTML}.`));
        }, { once: true });
    });
}

/**
 * Puts the page beside the splash of the host. Logs when the page opened, and then that it draws what it opens with,
 * once its pictures loaded and it drew the next frame.
 */
export async function OpenPage(view: IPageView): Promise<void> {
    LogPhase("PageOpened", 0);
    await view.StepAside();
    await Promise.all(Array.from(document.images).filter(image => !image.complete).map(Loaded));
    await NextFrame(window);
    LogPhase("PageShown");
}