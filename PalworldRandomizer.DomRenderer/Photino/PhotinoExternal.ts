import { NextFrame } from "../Renderer/Splash.ts";

/** The kinds of the messages that a page hands the app, each named by the tag that starts its message. */
export type HostMessageKind = "Shown" | "Ready" | "Report" | "Error" | "Phase" | "Minimize" | "Maximize" | "Close"
    | "DragStart" | "DragTo";

/** The kinds of the messages that the app hands the page, each named by the tag that starts its message. */
const _pageMessageKinds = ["Update", "ButtonName"] as const;

/** A message of the app. */
interface IPageMessage {
    /** The kind of the message. */
    readonly Kind: (typeof _pageMessageKinds)[number];

    /** The text after the tag. */
    readonly Text: string;
}

/** The phases of the start that end in the page. */
type PagePhase = "PageOpened" | "PageShown" | "RendererStarted" | "FirstUpdateApplied" | "UIShown";

/** The object window.external that Photino gives the page, which carries the messages between the page and the app. */
export declare interface IPhotinoExternal {
    /** Hands the app the text of a message. */
    sendMessage(message: string): void;

    /** Takes the call that Photino hands the text of each message of the app. */
    receiveMessage(callback: (message: string) => void): void;
}

/** The character between the tag of a message and its text. */
const _separator = ":";

/** Whether the value is the window.external of Photino. */
function IsPhotinoExternal(value: unknown): value is IPhotinoExternal {
    return typeof value === "object" && value !== null && "sendMessage" in value
        && typeof value.sendMessage === "function" && "receiveMessage" in value
        && typeof value.receiveMessage === "function";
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

/** The kind and the text of the message of the app. Throws when the message starts with no known tag. */
export function ReadMessage(message: string): IPageMessage {
    const kind = _pageMessageKinds.find(known => message.startsWith(`${known}${_separator}`));

    if (kind === undefined) {
        throw new Error(`The app handed the page a message of no known kind: ${message}`);
    }

    return { Kind: kind, Text: message.slice(kind.length + _separator.length) };
}

/** Hands the app the phase of the start with the time at which it ended, in milliseconds since 1970. */
export function PostPhase(external: IPhotinoExternal, phase: PagePhase, time = performance.now()): void {
    Post(external, "Phase", `${phase} ${String(Math.round(performance.timeOrigin + time))}`);
}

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
 * Tells the app when the page opened, and then that it shows what it opens with, once its pictures loaded and it drew
 * the next frame.
 */
export async function OpenPage(external: IPhotinoExternal): Promise<void> {
    PostPhase(external, "PageOpened", 0);
    await Promise.all(Array.from(document.images).filter(image => !image.complete).map(Loaded));
    await NextFrame(window);
    PostPhase(external, "PageShown");
}