/** The kinds of the messages that this script hands the app, each named by the tag that starts its message. */
type HostMessageKind = "Ready" | "Report" | "Error" | "Minimize" | "Maximize" | "Close" | "MoveStart" | "MoveTo";

/** The kinds of the window buttons that this script draws, each the kind of the message that a press hands the app. */
type WindowButtonKind = Extract<HostMessageKind, "Minimize" | "Maximize" | "Close">;

/** The side of the window at which this script draws the move area and the window buttons. */
type WindowButtonSide = "Left" | "Right";

/** The object window.external that Photino gives the page, which carries the messages between the page and the app. */
declare interface IPhotinoExternal {
    /** Hands the app the text of a message. */
    sendMessage(message: string): void;

    /** Takes the call that Photino hands the text of each message of the app. */
    receiveMessage(callback: (message: string) => void): void;
}

/** The character between the tag of a message and its text. */
const _separator = ":";

/** The address, relative to the page, to which this script posts each query of the renderer. */
const _askAddress = "ask";

/** The status of a request that the app answered. */
const _answeredStatus = 200;

/** The key of the query of the page's address that names the side of the window buttons. */
const _sideKey = "buttons";

/** The address, relative to the page, of the style sheet of the move area and the window buttons. */
const _styleSheetAddress = "window-buttons.css";

/** The class of the element that holds the move area and the window buttons. */
const _windowButtonsClass = "window-buttons";

/** The value of data-window-button of the move area. */
const _moveArea = "Move";

/** The window buttons in their order from the move area outward. */
const _windowButtons: readonly WindowButtonKind[] = ["Minimize", "Maximize", "Close"];

/** The value of button of a pointer event for the left button. */
const _leftButton = 0;

/** Whether the value is the window.external of Photino. */
function IsPhotinoExternal(value: unknown): value is IPhotinoExternal {
    return typeof value === "object" && value !== null && "sendMessage" in value
        && typeof value.sendMessage === "function" && "receiveMessage" in value
        && typeof value.receiveMessage === "function";
}

/** The window.external of Photino. Throws when the page runs outside Photino. */
function PhotinoExternal(): IPhotinoExternal {
    const external: unknown = Reflect.get(globalThis, "external");

    if (!IsPhotinoExternal(external)) {
        throw new Error("The page runs outside Photino, which gives it the calls of window.external.");
    }

    return external;
}

/** Hands the app the message of the kind with the text. */
function Post(external: IPhotinoExternal, kind: HostMessageKind, text = ""): void {
    external.sendMessage(`${kind}${_separator}${text}`);
}

/**
 * The app's decision on the query, which the app's page server answers to a synchronous request, so that the decision
 * arrives before the handler of the key returns. Throws when the server refuses the query.
 */
function Ask(message: string): string {
    const request = new XMLHttpRequest();
    request.open("POST", _askAddress, false);
    request.send(message);

    if (request.status !== _answeredStatus) {
        throw new Error(`The app refused a query with status ${String(request.status)}: ${request.responseText}`);
    }

    return request.responseText;
}

/** The text of an error for the app's error log: its stack where it has one, and otherwise its text. */
function ErrorText(error: unknown): string {
    return error instanceof Error ? error.stack ?? String(error) : String(error);
}

/** The side of the window buttons that the query of the address names. Throws when it names none. */
function ButtonSide(address: string): WindowButtonSide {
    const side = new URL(address).searchParams.get(_sideKey);

    if (side !== "Left" && side !== "Right") {
        throw new Error(`The address of the page names no side for the window buttons: ${address}`);
    }

    return side;
}

/** Adds the style sheet of the move area and the window buttons to the document, and settles once it applies. */
async function LoadStyleSheet(document: Document): Promise<void> {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = _styleSheetAddress;
    const loaded = new Promise<void>((resolve, reject) => {
        link.addEventListener("load", () => {
            resolve();
        }, { once: true });
        link.addEventListener("error", () => {
            reject(new Error(`The page did not load ${_styleSheetAddress}.`));
        }, { once: true });
    });
    document.head.append(link);
    await loaded;
}

/** The point of the pointer event on the screen, as the text of a message. */
function ScreenPoint(event: PointerEvent): string {
    return `${String(Math.round(event.screenX))},${String(Math.round(event.screenY))}`;
}

/** The move area, which hands the app the points on the screen of a drag with the left button. */
function MoveArea(document: Document, external: IPhotinoExternal): HTMLElement {
    const area = document.createElement("div");
    area.dataset.windowButton = _moveArea;
    area.addEventListener("pointerdown", event => {
        if (event.button !== _leftButton) {
            return;
        }

        area.setPointerCapture(event.pointerId);
        Post(external, "MoveStart", ScreenPoint(event));
    });
    area.addEventListener("pointermove", event => {
        if (area.hasPointerCapture(event.pointerId)) {
            Post(external, "MoveTo", ScreenPoint(event));
        }
    });
    return area;
}

/** The window button of the kind, which hands the app the message of its kind when it is pressed. */
function WindowButton(document: Document, kind: WindowButtonKind, external: IPhotinoExternal): HTMLButtonElement {
    const button = document.createElement("button");
    button.type = "button";
    button.tabIndex = -1;
    button.dataset.windowButton = kind;
    button.addEventListener("click", () => {
        Post(external, kind);
    });
    return button;
}

/** Draws the move area and the window buttons at the side of the window. */
function DrawWindowButtons(document: Document, side: WindowButtonSide, external: IPhotinoExternal): void {
    const holder = document.createElement("div");
    holder.className = _windowButtonsClass;
    holder.dataset.side = side;
    holder.append(MoveArea(document, external), ..._windowButtons.map(kind => WindowButton(document, kind, external)));
    document.body.append(holder);
}

/**
 * Draws the move area and the window buttons, starts the renderer with the app's calls, hands the renderer each update
 * of the app and tells the app that the page takes updates.
 */
async function Start(external: IPhotinoExternal): Promise<void> {
    const renderer = await import("./renderer/Renderer/StartRenderer.js");
    await LoadStyleSheet(document);
    DrawWindowButtons(document, ButtonSide(location.href), external);
    const apply = renderer.StartRenderer(document, {
        Send(message) {
            Post(external, "Report", message);
        },
        Ask,
        Fail(error) {
            Post(external, "Error", ErrorText(error));
        },
    });
    external.receiveMessage(apply);
    Post(external, "Ready");

    if (new URL(location.href).searchParams.get("fault") === "BadState") {
        setTimeout(() => {
            apply("{\"Kind\":\"a bad update that the failure trial planted\"");
        }, 1000);
    }
}

/** Starts the page, and hands the app each error of the start before it throws it again. */
async function Run(): Promise<void> {
    const external = PhotinoExternal();

    try {
        await Start(external);
    } catch (error: unknown) {
        Post(external, "Error", ErrorText(error));
        throw error;
    }
}

await Run();