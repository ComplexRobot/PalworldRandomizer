import { StartRenderer } from "./renderer/Renderer/StartRenderer.js";

/** The custom properties of the room that the window buttons and the move area take at each end of the strip. */
const _roomProperties = { Left: "--window-button-room-left", Right: "--window-button-room-right" } as const;

/** The width of the move area left of the window buttons in pixels. */
const _moveWidth = 40;

/** The CSS length from the left edge of the window to the right edge of the window buttons at its right end. */
const _buttonsLeft = "calc(env(titlebar-area-x, 0px) + env(titlebar-area-width, 100vw))";

/** The CSS values of the room at each end of the strip: the buttons left of the title bar area, and right of it. */
const _roomValues = {
    Left: "env(titlebar-area-x, 0px)",
    Right: `calc(100vw - ${_buttonsLeft} + ${String(_moveWidth)}px)`,
} as const;

/** The custom properties of the shared style sheet that give the window buttons their colors and height. */
const _buttonStyleProperties = {
    Color: "--color-chrome",
    SymbolColor: "--color-text-dim",
    Height: "--strip-row-height",
} as const;

/** The symbol of the move area, the arrows of ArrowMove in Fluent System Icons. */
const _moveSymbol = "\u{F8E5}";

/** The style of the move area: a box left of the window buttons that moves the window when dragged. */
const _moveAreaStyle: ReadonlyMap<string, string> = new Map([
    ["position", "fixed"],
    ["top", "env(titlebar-area-y, 0px)"],
    ["left", `calc(${_buttonsLeft} - ${String(_moveWidth)}px)`],
    ["width", `${String(_moveWidth)}px`],
    ["height", "var(--strip-row-height)"],
    ["display", "flex"],
    ["align-items", "center"],
    ["justify-content", "center"],
    ["font-family", "var(--symbol-font)"],
    ["font-size", "16px"],
    ["color", "var(--color-text-dim)"],
    ["-webkit-app-region", "drag"],
    ["z-index", "1"],
]);

/** The selector of the splash of the shared page. */
const _splashSelector = ".splash";

/** The class that closes the splash. */
const _splashCloseClass = "splash-close";

/** The line that this script logs once the splash closed, which the start check of the Electron host waits for. */
const _splashClosedLine = "The splash closed.";

/** The text of an error for the app's error log: its stack where it has one, and otherwise its text. */
function ErrorText(error: unknown): string {
    return error instanceof Error ? error.stack ?? String(error) : String(error);
}

/** Gives each end of the strip the room of the window buttons and the move area, as lengths in pixels. */
function KeepRoom(document: Document): void {
    const root = document.documentElement.style;

    for (const side of ["Left", "Right"] as const) {
        CSS.registerProperty({ name: _roomProperties[side], syntax: "<length>", inherits: true, initialValue: "0px" });
        root.setProperty(_roomProperties[side], _roomValues[side]);
    }
}

/** Draws the move area left of the window buttons. */
function DrawMoveArea(document: Document): void {
    const area = document.createElement("div");
    area.textContent = _moveSymbol;
    _moveAreaStyle.forEach((value, property) => {
        area.style.setProperty(property, value);
    });
    document.body.append(area);
}

/** Has the host draw the window buttons in the colors and the height of the shared style sheet. */
function RestyleButtons(document: Document): void {
    const style = getComputedStyle(document.documentElement);
    window.PalworldHost.Restyle({
        Color: style.getPropertyValue(_buttonStyleProperties.Color),
        SymbolColor: style.getPropertyValue(_buttonStyleProperties.SymbolColor),
        Height: parseFloat(style.getPropertyValue(_buttonStyleProperties.Height)),
    });
}

/** Logs a line once the splash of the page closes. */
function LogSplashClose(document: Document): void {
    const splash = document.querySelector(_splashSelector);

    if (splash === null) {
        throw new Error(`The page holds no element ${_splashSelector}`);
    }

    const observer = new MutationObserver(() => {
        if (splash.classList.contains(_splashCloseClass)) {
            console.info(_splashClosedLine);
            observer.disconnect();
        }
    });
    observer.observe(splash, { attributes: true });
}

/** Starts the renderer in this page with the calls of the preload script and hands it each update of the app. */
function Start(document: Document): void {
    const bridge = window.PalworldHost;
    KeepRoom(document);
    DrawMoveArea(document);
    RestyleButtons(document);
    LogSplashClose(document);
    const apply = StartRenderer(document, {
        Send(message) {
            bridge.Send(message);
        },
        Ask: message => bridge.Ask(message),
        Fail(error) {
            bridge.Fail(ErrorText(error));
        },
    });
    window.addEventListener("unhandledrejection", event => {
        bridge.Fail(ErrorText(event.reason));
    });
    bridge.Listen(apply);
}

Start(document);
