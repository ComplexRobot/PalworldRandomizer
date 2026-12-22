/** The kinds of the messages that this script hands the app, each named by the tag that starts its message. */
type HostMessageKind = "Ready" | "Report" | "Error" | "Minimize" | "Maximize" | "Close" | "MoveStart" | "MoveTo"
    | "Timing";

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
const _styleSheetAddress = "renderer/Photino/window-buttons.css";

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

/** Diagnostic only: hands the app the step of the page's start with the milliseconds since 1970. */
function Mark(external: IPhotinoExternal, step: string): void {
    Post(external, "Timing", `${String(performance.timeOrigin + performance.now())} ${step}`);
}

/** Diagnostic only: runs the action once the next frame has been drawn, in the frame after it. */
function AfterFrame(action: () => void): void {
    requestAnimationFrame(() => {
        requestAnimationFrame(action);
    });
}

/** Diagnostic only: the state of the search box and the splash. */
function UiState(document: Document): string {
    const box = document.querySelector("input");
    const splash = document.querySelector(".splash");
    const rectangle = box === null ? "none" : JSON.stringify(box.getBoundingClientRect());
    const splashClass = splash?.className ?? "none";
    const input = `input ${String(box !== null)} disabled ${String(box?.disabled)}`;
    return `${input} rectangle ${rectangle} splash ${splashClass}`;
}

/** Diagnostic only: the line of the performance entry. */
function EntryLine(entry: PerformanceEntry): string {
    const response = entry instanceof PerformanceResourceTiming
        ? `${entry.responseStart.toFixed(0)}-${entry.responseEnd.toFixed(0)}`
        : "";
    const size = entry instanceof PerformanceResourceTiming
        ? ` size ${String(entry.encodedBodySize)} request ${entry.requestStart.toFixed(0)} response ${response}`
        : "";
    const times = `start ${entry.startTime.toFixed(0)} duration ${entry.duration.toFixed(0)}`;
    return `${entry.entryType} ${entry.name} ${times}${size}`;
}

/** Diagnostic only: the family and status of each font face of the document. */
function FontStates(document: Document): string {
    const states: string[] = [];
    document.fonts.forEach(face => {
        states.push(`${face.family} ${face.weight} ${face.status}`);
    });
    return states.join(", ");
}

/** Diagnostic only: marks each pause of the page's thread longer than 30 ms in the first 5 seconds. */
function WatchPauses(external: IPhotinoExternal): void {
    const last = { time: performance.now() };
    const timer = setInterval(() => {
        const now = performance.now();

        if (now - last.time > 30) {
            Mark(external, `the page's thread paused ${(now - last.time).toFixed(0)} ms`);
        }

        last.time = now;

        if (now > 5000) {
            clearInterval(timer);
        }
    }, 5);
}

/** Diagnostic only: marks the font loads, the load event, and the resources and the state later. */
function WatchStart(external: IPhotinoExternal): void {
    WatchPauses(external);
    document.fonts.addEventListener("loadingdone", event => {
        Mark(external, `font loading done: ${event.fontfaces.map(face => face.family).join(", ")}`);
    });
    document.fonts.addEventListener("loading", event => {
        Mark(external, `font loading: ${event.fontfaces.map(face => face.family).join(", ")}`);
    });
    Mark(external, `fonts at start: ${FontStates(document)}`);
    void document.fonts.ready.then(() => {
        Mark(external, `fonts ready: ${FontStates(document)}`);
    });
    addEventListener("load", () => {
        Mark(external, "load event");
    });
    [3000, 10000, 20000].forEach(delay => {
        setTimeout(() => {
            Mark(external, `entries at ${String(delay)} ms:\n${performance.getEntries().map(EntryLine).join("\n")}`);
            Mark(external, `state at ${String(delay)} ms: ${UiState(document)}; fonts: ${FontStates(document)}`);
        }, delay);
    });
}

/** Diagnostic only: the call that applies an update and marks its size, its time and the state after it. */
function TimedApply(external: IPhotinoExternal, apply: (message: string) => void): (message: string) => void {
    return message => {
        const before = performance.now();
        apply(message);
        const took = (performance.now() - before).toFixed(1);
        Mark(external, `applied ${String(message.length)} chars in ${took} ms; ${UiState(document)}`);
        AfterFrame(() => {
            Mark(external, `frame after the apply; ${UiState(document)}`);
        });
    };
}

/**
 * Draws the move area and the window buttons, starts the renderer with the app's calls, hands the renderer each update
 * of the app and tells the app that the page takes updates.
 */
async function Start(external: IPhotinoExternal): Promise<void> {
    Post(external, "Timing", `${String(performance.timeOrigin)} navigation start`);
    Mark(external, "host script runs");
    AfterFrame(() => {
        Mark(external, `first frame drawn; ${UiState(document)}`);
    });
    WatchStart(external);
    const renderer = await import("./renderer/Renderer/StartRenderer.js");
    Mark(external, "renderer modules imported");
    await LoadStyleSheet(document);
    Mark(external, "window button style sheet loaded");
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
    external.receiveMessage(TimedApply(external, apply));
    Mark(external, "renderer started");
    Post(external, "Ready");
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