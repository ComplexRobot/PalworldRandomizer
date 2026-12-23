/** The calls of a window that wait for its next frame. */
type FrameView = Pick<Window, "requestAnimationFrame" | "setTimeout">;

/** The class that closes the splash. */
const _splashCloseClass = "splash-close";

/** The attribute of the shared page that keeps the mount element out of reach of input while the splash covers it. */
const _inertAttribute = "inert";

/** The state of a document whose style sheets and pictures have loaded. */
const _complete = "complete";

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

/** Whether the document has loaded its style sheets, its fonts and its pictures. */
function IsLoaded(document: Document): boolean {
    return document.readyState === _complete && document.fonts.status === _loaded
        && Array.from(document.images).every(image => image.complete);
}

/**
 * Closes the splash after the first frame in which the document of the mount element is loaded, and lets the mount
 * element take input.
 */
export async function CloseSplash(view: FrameView, mount: HTMLElement, splash: HTMLElement): Promise<void> {
    const document = mount.ownerDocument;

    do {
        await NextFrame(view);
    } while (!IsLoaded(document));

    splash.classList.add(_splashCloseClass);
    mount.removeAttribute(_inertAttribute);
}