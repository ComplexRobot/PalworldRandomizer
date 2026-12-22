/** The event that the document dispatches once the splash closed and the whole UI shows. */
export const UIShownEvent = "uishown";

/** The class that closes the splash. */
const _splashCloseClass = "splash-close";

/** The attribute of the shared page that keeps the mount element out of reach of input while the splash covers it. */
const _inertAttribute = "inert";

/** The state of a document whose style sheets and pictures have loaded. */
const _complete = "complete";

/** The status of a font set that waits for no font. */
const _loaded = "loaded";

/** The selector of an element that waits for presentation to place its parts, such as a measured tab strip. */
const _busySelector = "[aria-busy=\"true\"]";

/** Settles after the page drew its next frame, whose styles, layout and resize observers have run by then. */
export function NextFrame(view: Pick<Window, "requestAnimationFrame" | "setTimeout">): Promise<void> {
    return new Promise(resolve => {
        view.requestAnimationFrame(() => {
            view.setTimeout(resolve);
        });
    });
}

/** Whether the document has loaded its style sheets, its fonts and its pictures and none of its elements is busy. */
function IsLoaded(document: Document): boolean {
    return document.readyState === _complete && document.fonts.status === _loaded
        && Array.from(document.images).every(image => image.complete) && document.querySelector(_busySelector) === null;
}

/**
 * Closes the splash after the first frame in which the UI of the mount element is loaded and placed, lets the mount
 * element take input and then dispatches the event that says so on the document.
 */
export async function CloseSplash(view: Window & typeof globalThis, mount: HTMLElement,
    splash: HTMLElement): Promise<void> {
    const document = mount.ownerDocument;

    const started = performance.now();
    const notes: string[] = [];

    do {
        await NextFrame(view);
        const waits = [document.readyState, document.fonts.status,
            Array.from(document.images).filter(image => !image.complete).map(image => image.src).join(),
            String(document.querySelectorAll(_busySelector).length), document.visibilityState].join("|");
        notes.push(`${String(Math.round(performance.now() - started))}:${waits}`);
    } while (!IsLoaded(document));

    const resources = performance.getEntriesByType("resource").filter((entry): entry is PerformanceResourceTiming =>
        entry instanceof PerformanceResourceTiming).map(entry => `${entry.name.split("/").slice(-1).join()} `
            + `${String(Math.round(entry.startTime))}-${String(Math.round(entry.responseEnd))}`);
    const navigation = performance.getEntriesByType("navigation").map(entry => JSON.stringify(entry));
    const kept = notes.filter((note, index) => index === 0 || index === notes.length - 1
        || note.split(":")[1] !== notes[index - 1]?.split(":")[1]);
    document.dispatchEvent(new view.CustomEvent("trialnotes", {
        detail: `closing from ${String(Math.round(started))} frames ${String(notes.length)} `
            + `${kept.join(" ")} || ${resources.join(" ")} || ${navigation.join()}`,
    }));

    splash.classList.add(_splashCloseClass);
    mount.removeAttribute(_inertAttribute);
    document.dispatchEvent(new view.CustomEvent(UIShownEvent));
}