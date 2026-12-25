import { IsSecurityError } from "./IsSecurityError.ts";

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

/** The selector of the style sheets of the app, without those that a browser extension adds. */
const _styleSheetSelector = "link[rel=stylesheet][href^=\"Assets/\"]";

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

/**
 * Whether the style sheet of the link loaded. In place of one that did not, a browser gives none, one without rules or,
 * like Chromium, one whose rules it does not let the page read.
 */
function HasRules(link: HTMLLinkElement): boolean {
    try {
        return link.sheet !== null && link.sheet.cssRules.length > 0;
    } catch (error: unknown) {
        if (IsSecurityError(error)) {
            return false;
        }

        throw error;
    }
}

/** Throws when a style sheet of the app did not load into the loaded document. */
function RequireStyleSheets(document: Document): void {
    const failed = Array.from(document.querySelectorAll<HTMLLinkElement>(_styleSheetSelector))
        .find(link => !HasRules(link));

    if (failed !== undefined) {
        throw new Error(`The style sheet ${failed.href} did not load.`);
    }
}

/** Adds the text to the splash of the document, for an error that keeps the UI from showing. */
export function TellInSplash(document: Document, text: string): void {
    const message = document.createElement("p");
    message.setAttribute("role", "alert");
    message.textContent = text;
    document.querySelector(SplashSelector)?.append(message);
}

/**
 * Closes the splash after the first frame in which the document of the mount element is loaded, and lets the mount
 * element take input. Leaves the splash open and throws when one of the app's style sheets did not load.
 */
export async function CloseSplash(view: FrameView, mount: HTMLElement, splash: HTMLElement): Promise<void> {
    const document = mount.ownerDocument;

    do {
        await NextFrame(view);
    } while (!IsLoaded(document));

    RequireStyleSheets(document);
    splash.classList.add(_splashCloseClass);
    mount.removeAttribute(_inertAttribute);
}