import { NextFrame } from "../Renderer/Splash.ts";

/** The kinds of the messages that the page hands the app, each named by the tag that starts its message. */
type HostMessageKind =
    "Error" | "Phase" | "Minimize" | "ToggleMaximized" | "Close" | "DragStart" | "DragTo";

/** The phases of the start that end in the page. */
type PagePhase = "PageOpened" | "PageShown" | "UIShown";

/** The object window.external that Photino gives the page, which carries its messages to the app. */
export declare interface IPhotinoExternal {
    /** Hands the app the text of a message. */
    sendMessage(message: string): void;
}

/** The character between the tag of a message and its text. */
const _separator = ":";

/** Whether the value is the window.external of Photino. */
function IsPhotinoExternal(value: unknown): value is IPhotinoExternal {
    return typeof value === "object" && value !== null && "sendMessage" in value
        && typeof value.sendMessage === "function";
}

/** The window.external of Photino. Throws when the page runs outside Photino. */
export function PhotinoExternal(): IPhotinoExternal {
    const external: unknown = Reflect.get(globalThis, "external");

    if (!IsPhotinoExternal(external)) {
        throw new Error("The page runs outside Photino, which gives it the calls of window.external.");
    }

    return external;
}

/** Hands the app the message of the kind with the text. */
export function Post(external: IPhotinoExternal, kind: HostMessageKind, text = ""): void {
    external.sendMessage(`${kind}${_separator}${text}`);
}

/** Hands the app the phase of the start with the time at which it ended, in milliseconds since 1970. */
export function PostPhase(external: IPhotinoExternal, phase: PagePhase, time = performance.now()): void {
    Post(external, "Phase", `${phase} ${String(Math.round(performance.timeOrigin + time))}`);
}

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
 * Tells the app when the page opened, and then that it shows what it opens with, once its pictures loaded and it drew
 * the next frame.
 */
export async function OpenPage(external: IPhotinoExternal): Promise<void> {
    PostPhase(external, "PageOpened", 0);
    await Promise.all(Array.from(document.images).filter(image => !image.complete).map(Loaded));
    await NextFrame(window);
    PostPhase(external, "PageShown");
}