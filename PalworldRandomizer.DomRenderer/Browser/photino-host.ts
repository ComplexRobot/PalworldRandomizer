import { ErrorText, RunDotnet } from "./dotnet-start.js";

/** What a message of this script asks the window for or reports, as the host's WindowMessageKind names it. */
type WindowMessageKind = "Minimize" | "Maximize" | "Close" | "Move" | "Error" | "Drawn" | "Key";

/** The end of the tab strip's first row where the window buttons sit. */
type ButtonSide = "left" | "right";

/** A message of this script to the window of the host process, which reads it as JSON. */
interface IWindowMessage {
    /** What the message asks for or reports. */
    readonly Kind: WindowMessageKind;

    /** For Move, the distance to the right in CSS pixels. */
    readonly Right?: number;

    /** For Move, the distance down in CSS pixels. */
    readonly Down?: number;

    /** For Error and Key, the text. */
    readonly Text?: string;
}

/** A window button: the symbol it shows and the kind of message that a click on it sends. */
interface IWindowButton {
    /** The character of the button's symbol in Fluent System Icons. */
    readonly Symbol: string;

    /** The kind of message that a click on the button sends. */
    readonly Kind: WindowMessageKind;
}

/** The window buttons, in their order at the right end of the strip. */
const _windowButtons: readonly IWindowButton[] = [
    { Symbol: "\uEBD0", Kind: "Minimize" },
    { Symbol: "\uF291", Kind: "Maximize" },
    { Symbol: "\uF369", Kind: "Close" },
];

/** The character of the move area's symbol in Fluent System Icons, the arrows in four directions. */
const _moveSymbol = "\uF8E5";

/** The style sheet of the window buttons and the move area, relative to the page. */
const _styleSheetUrl = "renderer/Browser/window-buttons.css";

/** The class of the element that holds the window buttons and the move area. */
const _buttonsClass = "window-buttons";

/** The class of the move area. */
const _moveClass = "window-move";

/** The selector of the splash of the shared page. */
const _splashSelector = ".splash";

/** The class that the renderer adds to the splash once it applied its first update. */
const _splashCloseClass = "splash-close";

/** The name of the shared memory that the app's threads need, which engines give only some pages. */
const _sharedMemoryName = "SharedArrayBuffer";

/** The parameter of the page's address by which the host names the end of the strip for the window buttons. */
const _sideParameter = "window-buttons";

/** The name of the object that Photino adds to the page's window. */
const _externalName = "external";

/** The name of the call of that object that hands the text of a message to the window of the host process. */
const _sendName = "sendMessage";

/** The highest number of the main mouse buttons, the right one; side buttons have higher numbers. */
const _rightButton = 2;

/**
 * Hands the message to the window of the host process through the call that Photino adds to the page's
 * window.external. Throws when the page runs outside Photino.
 */
function Send(message: IWindowMessage): void {
    const external: unknown = Reflect.get(window, _externalName);
    const send: unknown = external instanceof Object ? Reflect.get(external, _sendName) : undefined;

    if (typeof send !== "function") {
        throw new Error(`The page runs outside Photino, which gives it window.${_externalName}.${_sendName}.`);
    }

    Reflect.apply(send, external, [JSON.stringify(message)]);
}

/** Hands each uncaught error and unhandled rejection of the page to the host process. */
function ReportErrors(view: Window): void {
    view.addEventListener("error", event => {
        Send({ Kind: "Error", Text: ErrorText(event.error ?? event.message) });
    });
    view.addEventListener("unhandledrejection", event => {
        Send({ Kind: "Error", Text: ErrorText(event.reason) });
    });
}

/** Tells the host process once the renderer closed the splash, after it applied its first update. */
function ReportDrawn(document: Document): void {
    const splash = document.querySelector(_splashSelector);

    if (splash === null) {
        throw new Error(`The page holds no element ${_splashSelector}`);
    }

    const observer = new MutationObserver(() => {
        if (splash.classList.contains(_splashCloseClass)) {
            observer.disconnect();
            Send({ Kind: "Drawn" });
        }
    });
    observer.observe(splash, { attributeFilter: ["class"] });
}

/** The name of the key and its modifiers, such as Control+Shift+KeyT. */
function KeyName(event: KeyboardEvent): string {
    const modifiers = { Control: event.ctrlKey, Meta: event.metaKey, Alt: event.altKey, Shift: event.shiftKey };
    return [...Object.entries(modifiers).filter(([, held]) => held).map(([name]) => name), event.code].join("+");
}

/** Tells the host process each key pressed with Control or Meta and each side button that reaches the page. */
function ReportKeys(document: Document): void {
    document.addEventListener("keydown", event => {
        if (event.ctrlKey || event.metaKey) {
            Send({ Kind: "Key", Text: `the key ${KeyName(event)}` });
        }
    }, { capture: true });
    document.addEventListener("mousedown", event => {
        if (event.button > _rightButton) {
            Send({ Kind: "Key", Text: `the mouse button ${String(event.button)}` });
        }
    }, { capture: true });
}

/** Lets the area move the window while the left button is held on it, by the distance the pointer moves. */
function FollowMoves(area: HTMLElement): void {
    area.addEventListener("pointerdown", down => {
        if (down.button !== 0) {
            return;
        }

        area.setPointerCapture(down.pointerId);
        const last = { Left: down.screenX, Top: down.screenY };
        const follow = (move: PointerEvent): void => {
            Send({ Kind: "Move", Right: move.screenX - last.Left, Down: move.screenY - last.Top });
            last.Left = move.screenX;
            last.Top = move.screenY;
        };
        area.addEventListener("pointermove", follow);
        area.addEventListener("lostpointercapture", () => {
            area.removeEventListener("pointermove", follow);
        }, { once: true });
    });
}

/** The window button, which sends its kind of message when clicked. */
function WindowButton(document: Document, button: IWindowButton): HTMLButtonElement {
    const element = document.createElement("button");
    element.type = "button";
    element.textContent = button.Symbol;
    element.dataset.kind = button.Kind;
    element.addEventListener("click", () => {
        Send({ Kind: button.Kind });
    });
    return element;
}

/** Loads the style sheet of the window buttons and settles once it applies. */
async function LoadStyleSheet(document: Document): Promise<void> {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = _styleSheetUrl;
    const loaded = new Promise<void>((resolve, reject) => {
        link.addEventListener("load", () => {
            resolve();
        }, { once: true });
        link.addEventListener("error", () => {
            reject(new Error(`The page could not load ${_styleSheetUrl}`));
        }, { once: true });
    });
    document.head.append(link);
    await loaded;
}

/**
 * Draws the move area and the window buttons at the end of the strip's first row on the side, and keeps room for them
 * in the strip through the custom property that the renderer's style sheet reads for that side.
 */
async function DrawWindowButtons(document: Document, side: ButtonSide): Promise<void> {
    await LoadStyleSheet(document);
    const strip = document.createElement("div");
    strip.className = _buttonsClass;
    strip.dataset.side = side;
    const move = document.createElement("div");
    move.className = _moveClass;
    move.textContent = _moveSymbol;
    FollowMoves(move);
    strip.append(move, ..._windowButtons.map(button => WindowButton(document, button)));
    document.body.append(strip);
    document.documentElement.style.setProperty(`--window-button-room-${side}`,
        `${String(strip.getBoundingClientRect().width)}px`);
}

/** Draws the window buttons, then starts the app in the page, which the host serves cross-origin isolated. */
async function Start(): Promise<void> {
    ReportErrors(window);
    ReportKeys(document);
    ReportDrawn(document);
    await DrawWindowButtons(document, new URLSearchParams(location.search).get(_sideParameter) === "left"
        ? "left"
        : "right");

    if (!(_sharedMemoryName in globalThis)) {
        const isolated = String(crossOriginIsolated);
        throw new Error(`The page has no ${_sharedMemoryName}, which the app's threads need. Isolated: ${isolated}`);
    }

    await RunDotnet();
}

try {
    await Start();
} catch (error: unknown) {
    Send({ Kind: "Error", Text: ErrorText(error) });
}