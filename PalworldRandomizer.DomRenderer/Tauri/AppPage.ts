import type { ApplyUpdate } from "../Renderer/RendererHost.js";
import { UIShownEvent } from "../Renderer/Splash.ts";
import { StartRenderer } from "../Renderer/StartRenderer.ts";
import { type IAppFrame, ReadFrame } from "./AppFrame.ts";
import type { IAppProcess, IHostWindow } from "./DesktopHost.ts";
import { SetEditMenu } from "./EditMenu.ts";
import { LogPhase } from "./HostLog.ts";
import { Loaded } from "./PageOpening.ts";

/** The address, relative to the page, of the style sheet of the move area and the window buttons. */
const _styleSheetAddress = "renderer/Tauri/window-controls.css";

/** The class of the move area. */
const _moveAreaClass = "move-area";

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

/** Adds the style sheet of the move area and the window buttons, and settles once it applies. */
async function LoadStyleSheet(document: Document): Promise<void> {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = _styleSheetAddress;
    const loaded = Loaded(link);
    document.head.append(link);
    await loaded;
}

/**
 * Tells the style sheet the side of the window buttons, which the renderer draws, and draws the move area beside them,
 * a drag of which moves the window.
 */
function DrawMoveArea(document: Document, window: IHostWindow): void {
    document.documentElement.dataset.windowButtons = window.ButtonSide;
    const area = document.createElement("div");
    area.className = _moveAreaClass;
    area.addEventListener("pointerdown", event => {
        window.StartMove(event);
    });
    document.body.append(area);
}

/** Gives the app and its window what only macOS lacks without them: a menu that edits text and a shadow. */
async function CompleteMacApp(window: IHostWindow): Promise<void> {
    if (window.ButtonSide === "Left") {
        window.AddShadow();
        await SetEditMenu();
    }
}

/** Does what the frame of the app's process asks for. */
function TakeFrame(frame: IAppFrame, window: IHostWindow, apply: ApplyUpdate): void {
    switch (frame.Kind) {
        case "Update":
            apply(frame.Text);
            break;
        case "Minimize":
            window.Minimize();
            break;
        case "Maximize":
            window.Maximize();
            break;
        case "Restore":
            window.Restore();
            break;
        case "Close":
            window.Close();
            break;
    }
}

/** Does what each frame of the app's process asks for, and logs when the first one is done. */
function TakeFrames(app: IAppProcess, window: IHostWindow, apply: ApplyUpdate): void {
    let isFirst = true;
    app.TakeLines(line => {
        TakeFrame(ReadFrame(line), window, apply);

        if (isFirst) {
            isFirst = false;
            LogPhase("FirstUpdateApplied");
        }
    });
}

/**
 * Draws the move area, starts the renderer, which reports to the app's process, and then takes the frames of that
 * process. Logs each phase of the start that ends here.
 */
export async function StartAppPage(app: IAppProcess, window: IHostWindow): Promise<void> {
    CancelBrowserActions();
    await CompleteMacApp(window);
    document.addEventListener(UIShownEvent, () => {
        LogPhase("UIShown");
    }, { once: true });
    await LoadStyleSheet(document);
    DrawMoveArea(document, window);
    window.WatchMaximized(isMaximized => {
        app.Send("Maximized", String(isMaximized));
    });
    const apply = StartRenderer(document, {
        Send(message) {
            app.Send("Report", message);
        },
        Fail(text) {
            app.Send("Error", text);
        },
    });
    LogPhase("RendererStarted");
    TakeFrames(app, window, apply);
}