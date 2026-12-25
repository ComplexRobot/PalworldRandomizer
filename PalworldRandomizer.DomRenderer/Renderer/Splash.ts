/** The calls of a window that wait for its next frame. */
type FrameView = Pick<Window, "requestAnimationFrame" | "setTimeout">;

/** The selector of the splash of the shared page, which covers the page until the whole UI is loaded. */
export const SplashSelector = ".splash";

/** The class that closes the splash. */
const _splashCloseClass = "splash-close";

/** The attribute of the shared page that keeps the mount element out of reach of input while the splash covers it. */
const _inertAttribute = "inert";

/** The state of a document whose style sheets and pictures have loaded. */
const _complete = "complete";

/** The selector of the pictures of the app that load with the page, and not only once they come into view. */
const _pictureSelector = "img[src^=\"Assets/\"]:not([loading=\"lazy\"])";

/**
 * The selector of the files of the page that the UI needs: the first script and the style sheets of the app, without
 * those that a browser extension adds. The fonts are not among them, because some users have their browser block all.
 */
const _neededFileSelector = "script[src=\"Host.js\"], link[rel=stylesheet][href^=\"Assets/\"]";

/** The attribute of the root element that shows the message of a failed start in the splash. It holds the reason. */
const _failureAttribute = "data-failure";

/** The status of a font set that waits for no font. */
const _loaded = "loaded";

/** Settles after the page drew its next frame, whose styles, layout and resize observers have run by then. */
export function NextFrame(view: FrameView): Promise<void> {
    return new Promise(resolve => {
        view.requestAnimationFrame(() => {
            view.setTimeout(resolve);
        });
    });
}

/** Whether the document has loaded its style sheets and its fonts, and the pictures of the app. */
function IsLoaded(document: Document): boolean {
    const pictures = Array.from(document.querySelectorAll<HTMLImageElement>(_pictureSelector));
    return document.readyState === _complete && document.fonts.status === _loaded
        && pictures.every(picture => picture.complete);
}

/** Shows the message in the splash that the app could not start, and keeps the splash open for the reason. */
export function FailStart(document: Document, reason: string): void {
    document.documentElement.setAttribute(_failureAttribute, reason);
}

/**
 * Fails the start when a file of the page that the UI needs does not load. Ends when the user or a script leaves the
 * page, because the browser then cancels what still loads.
 */
export function WatchFiles(page: Pick<Window, "document" | "addEventListener" | "removeEventListener">): void {
    /** Fails the start when the event comes from a file that the UI needs. */
    function Take(event: Event): void {
        const failed = Array.from(page.document.querySelectorAll(_neededFileSelector))
            .find(file => file === event.target);

        if (failed !== undefined) {
            FailStart(page.document, `This file did not load: ${failed.outerHTML}`);
        }
    }

    page.addEventListener("error", Take, { capture: true });
    page.addEventListener("beforeunload", () => {
        page.removeEventListener("error", Take, { capture: true });
    });
}

/**
 * Closes the splash after the first frame in which the document of the mount element is loaded, and lets the mount
 * element take input. Leaves the splash open and throws when the start has failed.
 */
export async function CloseSplash(view: FrameView, mount: HTMLElement, splash: HTMLElement): Promise<void> {
    const document = mount.ownerDocument;

    do {
        await NextFrame(view);
    } while (!IsLoaded(document));

    const failure = document.documentElement.getAttribute(_failureAttribute);

    if (failure !== null) {
        throw new Error(failure);
    }

    splash.classList.add(_splashCloseClass);
    mount.removeAttribute(_inertAttribute);
}