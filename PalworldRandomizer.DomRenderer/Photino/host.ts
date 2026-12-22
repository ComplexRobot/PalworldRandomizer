import { ErrorText } from "../Renderer/ErrorText.ts";
import { UIShownEvent } from "../Renderer/Splash.ts";
import type { ApplyUpdate } from "../Renderer/RendererHost.js";
import { StartRenderer } from "../Renderer/StartRenderer.ts";
import { PhotinoExternal, Post, PostPageShown, PostPhase, ReadMessage } from "./PhotinoExternal.ts";
import type { HostMessageKind, IPhotinoExternal } from "./PhotinoExternal.ts";

/** The kinds of the window buttons that this script draws, each the kind of the message that a press hands the app. */
type WindowButtonKind = Extract<HostMessageKind, "Minimize" | "Maximize" | "Close">;

/** The side of the window at which this script draws the move area and the window buttons. */
type WindowButtonSide = "Left" | "Right";

/** The key of the query of the page's address that names the side of the window buttons. */
const _sideKey = "buttons";

/** The address, relative to the page, of the style sheet of the move area, the window buttons and the handles. */
const _styleSheetAddress = "renderer/Photino/window-controls.css";

/** The class of the element that holds the move area and the window buttons. */
const _windowButtonsClass = "window-buttons";

/** An edge of the window, which a drag of a resize handle moves. */
type WindowEdge = "Left" | "Top" | "Right" | "Bottom";

/** The value of data-window-button of the move area. */
const _moveArea = "Move";

/** The window buttons in their order from the move area outward. */
const _windowButtons: readonly WindowButtonKind[] = ["Minimize", "Maximize", "Close"];

/** The attribute that holds the accessible name of an element. */
const _nameAttribute = "aria-label";

/** The class of each resize handle. */
const _resizeHandleClass = "resize-handle";

/** The edges that each resize handle moves, those of a side first, so that a corner lies over the sides it joins. */
const _handleEdges: readonly (readonly WindowEdge[])[] = [
    ["Left"], ["Top"], ["Right"], ["Bottom"],
    ["Left", "Top"], ["Right", "Top"], ["Left", "Bottom"], ["Right", "Bottom"],
];

/** The value of button of a pointer event for the left button. */
const _leftButton = 0;

/** The keys that reload the page in WebView2. */
const _reloadKeys: readonly string[] = ["F5", "BrowserRefresh"];

/** The letter key that reloads the page in WebView2 with Control. */
const _reloadLetter = "r";

/** Whether the key press reloads the page, which the app would not draw again. */
function ReloadsPage(event: KeyboardEvent): boolean {
    return _reloadKeys.includes(event.key) || (event.ctrlKey && event.key.toLowerCase() === _reloadLetter);
}

/** Cancels what the web view does itself that no app window does: its context menu and the reload of the page. */
function CancelBrowserActions(): void {
    document.addEventListener("contextmenu", event => {
        event.preventDefault();
    });
    document.addEventListener("keydown", event => {
        if (ReloadsPage(event)) {
            event.preventDefault();
        }
    });
}

/** The side of the window buttons that the query of the address names. Throws when it names none. */
function ButtonSide(address: string): WindowButtonSide {
    const side = new URL(address).searchParams.get(_sideKey);

    if (side !== "Left" && side !== "Right") {
        throw new Error(`The address of the page names no side for the window buttons: ${address}`);
    }

    return side;
}

/** Adds the style sheet of the move area, the window buttons and the handles, and settles once it applies. */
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

/**
 * Makes the element hand the app the points on the screen of each drag of it with the left button: the start with the
 * edges of the window that the drag moves, none for the whole window, and then each move.
 */
function HandOverDrags(element: HTMLElement, external: IPhotinoExternal, edges: readonly WindowEdge[]): void {
    element.addEventListener("pointerdown", event => {
        if (event.button !== _leftButton) {
            return;
        }

        element.setPointerCapture(event.pointerId);
        Post(external, "DragStart", [ScreenPoint(event), ...edges].join());
    });
    element.addEventListener("pointermove", event => {
        if (element.hasPointerCapture(event.pointerId)) {
            Post(external, "DragTo", ScreenPoint(event));
        }
    });
}

/** The move area, a drag of which moves the window. */
function MoveArea(document: Document, external: IPhotinoExternal): HTMLElement {
    const area = document.createElement("div");
    area.dataset.windowButton = _moveArea;
    HandOverDrags(area, external, []);
    return area;
}

/** The handle at the edges of the window, a drag of which moves those edges. */
function ResizeHandle(document: Document, edges: readonly WindowEdge[], external: IPhotinoExternal): HTMLElement {
    const handle = document.createElement("div");
    handle.className = _resizeHandleClass;
    handle.dataset.edges = edges.join(" ");
    HandOverDrags(handle, external, edges);
    return handle;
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

/**
 * Draws the move area and the window buttons at the side of the window, and the resize handles along its edges where
 * the buttons are on the right. The buttons are on the left on macOS alone, whose frameless windows the system resizes.
 */
function DrawWindowControls(document: Document, side: WindowButtonSide, external: IPhotinoExternal): void {
    const holder = document.createElement("div");
    holder.className = _windowButtonsClass;
    holder.dataset.side = side;
    holder.append(MoveArea(document, external), ..._windowButtons.map(kind => WindowButton(document, kind, external)));
    document.body.append(holder);

    if (side === "Right") {
        document.body.append(..._handleEdges.map(edges => ResizeHandle(document, edges, external)));
    }
}

/** Gives the window button that the text of a ButtonName message names the name after it. Throws for any other text. */
function NameWindowButton(text: string): void {
    const kind = _windowButtons.find(button => text.startsWith(`${button} `));
    const button = document.querySelector(`[data-window-button="${String(kind)}"]`);

    if (kind === undefined || button === null) {
        throw new Error(`The app named no window button: ${text}`);
    }

    button.setAttribute(_nameAttribute, text.slice(kind.length + 1));
}

/** Applies each update of the app and names the window buttons, and tells the app once the first update is applied. */
function TakeMessages(external: IPhotinoExternal, apply: ApplyUpdate): void {
    let isFirst = true;
    external.receiveMessage(message => {
        const { Kind: kind, Text: text } = ReadMessage(message);

        if (kind === "ButtonName") {
            NameWindowButton(text);
            return;
        }

        apply(text);

        if (isFirst) {
            isFirst = false;
            PostPhase(external, "FirstUpdateApplied");
        }
    });
}

/**
 * Waits until the splash shows, draws the move area, the window buttons and the resize handles, starts the renderer
 * with the app's calls, takes the messages of the app and tells the app that it does. Tells the app each phase of the
 * start.
 */
async function Start(external: IPhotinoExternal): Promise<void> {
    CancelBrowserActions();
    document.addEventListener("trialnotes", event => {
        Post(external, "Phase", `Notes ${String(Reflect.get(event, "detail"))}`);
    }, { once: true });
    document.addEventListener(UIShownEvent, () => {
        PostPhase(external, "UIShown");
    }, { once: true });
    if (Reflect.get(globalThis, "booted") !== true) {
        PostPhase(external, "PageOpened", 0);
        await PostPageShown(external);
        Post(external, "Shown");
    }


    if (location.search.includes("late")) {
        for (const address of ["renderer/Fonts/fonts.css", "renderer/Styles/Renderer.css"]) {
            const link = document.createElement("link");
            link.rel = "stylesheet";
            link.href = address;
            document.head.append(link);
        }
    }

    await LoadStyleSheet(document);
    DrawWindowControls(document, ButtonSide(location.href), external);
    const apply = StartRenderer(document, {
        Send(message) {
            Post(external, "Report", message);
        },
        Fail(text) {
            Post(external, "Error", text);
        },
    });
    TakeMessages(external, apply);
    PostPhase(external, "RendererStarted");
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