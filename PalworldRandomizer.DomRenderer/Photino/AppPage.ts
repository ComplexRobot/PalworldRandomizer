import type { IHostWindow } from "../UI/Host/IHostWindow.js";
import type { WindowEdge } from "../UI/Host/WindowEdge.js";
import { StartUI } from "../UI/StartUI.tsx";
import { type IPhotinoExternal, Post, PostPhase } from "./PhotinoExternal.ts";

/** The key of the query of the page's address that names the side of the window buttons. */
const _sideKey = "buttons";

/** The keys that reload the page in WebView2. */
const _reloadKeys: readonly string[] = ["F5", "BrowserRefresh"];

/** The letter key that reloads the page in WebView2 with Control. */
const _reloadLetter = "r";

/** Whether the key press reloads the page, which would lose what the user did in it. */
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
function ButtonSide(address: string): IHostWindow["ButtonSide"] {
    const side = new URL(address).searchParams.get(_sideKey);

    if (side !== "Left" && side !== "Right") {
        throw new Error(`The address of the page names no side for the window buttons: ${address}`);
    }

    return side;
}

/** The point of the pointer event on the screen, as the text of a message. */
function ScreenPoint(event: PointerEvent): string {
    return `${String(Math.round(event.screenX))},${String(Math.round(event.screenY))}`;
}

/**
 * Hands the app the points on the screen of the drag that the press starts: the start with the edges of the window that
 * the drag moves, none for the whole window, and then each move until the release.
 */
function HandOverDrag(external: IPhotinoExternal, press: PointerEvent, edges: readonly WindowEdge[]): void {
    const pressed = press.target;

    if (!(pressed instanceof HTMLElement)) {
        return;
    }

    const release = new AbortController();
    pressed.setPointerCapture(press.pointerId);
    Post(external, "DragStart", [ScreenPoint(press), ...edges].join());
    pressed.addEventListener("pointermove", event => {
        Post(external, "DragTo", ScreenPoint(event));
    }, { signal: release.signal });
    pressed.addEventListener("lostpointercapture", () => {
        release.abort();
    }, { signal: release.signal });
}

/** The window of the app, with its buttons on the side, whose frame the app moves, resizes, minimizes and closes. */
function HostWindow(external: IPhotinoExternal, side: IHostWindow["ButtonSide"]): IHostWindow {
    return {
        ButtonSide: side,

        /** Asks the app to minimize the window. */
        Minimize() {
            Post(external, "Minimize");
        },

        /** Asks the app to maximize the window or to bring it back to its place and size. */
        ToggleMaximized() {
            Post(external, "ToggleMaximized");
        },

        /** Asks the app to close the window. */
        Close() {
            Post(external, "Close");
        },

        /** Hands the app the drag, which moves the whole window. */
        StartMove(press) {
            HandOverDrag(external, press, []);
        },

        /** Hands the app the drag, which moves the edges. */
        StartResize(press, edges) {
            HandOverDrag(external, press, edges);
        },
    };
}

/** Shows the UI with the window of the app, and tells the app once the whole UI shows. */
export async function StartAppPage(external: IPhotinoExternal): Promise<void> {
    CancelBrowserActions();
    await StartUI({
        BuildKind: "Desktop",
        Window: HostWindow(external, ButtonSide(location.href)),

        /** Hands the app the text. */
        ReportError(text) {
            Post(external, "Error", text);
        },
    });
    PostPhase(external, "UIShown");
}