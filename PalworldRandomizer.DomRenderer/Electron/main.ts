import { spawn, type ChildProcessByStdio } from "node:child_process";
import Path from "node:path";
import { createInterface } from "node:readline";
import type { Readable, Writable } from "node:stream";
import { app, BrowserWindow, ipcMain, Menu, type IpcMainEvent, type WebContents } from "electron";
import { Channels } from "./Channels.ts";

/** The kinds of the frames that this process writes to the app's .NET process. */
type HostFrameKind = "Report" | "Ask" | "Fail";

/** The kinds of the frames that the app's .NET process writes to this process. */
type AppFrameKind = "Update" | "Answer";

/** A frame from the app's .NET process: one line of its standard output. */
interface IAppFrame {
    /** The kind of the frame. */
    readonly Kind: AppFrameKind;

    /** The message that the frame carries. */
    readonly Text: string;
}

/** The app's .NET process, with pipes to its standard input and output and its errors in the output of this one. */
type AppProcess = ChildProcessByStdio<Writable, Readable, null>;

/** The name of the executable of the app's .NET process, which publishing puts in the resources folder. */
const _appName = "PalworldRandomizer.Electron";

/** The file name extension of an executable on Windows. */
const _windowsExtension = ".exe";

/** The page of the window, beside this script. */
const _pageFile = "index.html";

/** The preload script of the page, beside this script. */
const _preloadFile = "preload.js";

/** The size of the window when it opens, in pixels. */
const _windowSize = { Width: 1280, Height: 800 } as const;

/** The exit code of this process when the app's .NET process ends without one or this process meets an error. */
const _failureCode = 1;

/** Starts the app's .NET process from the resources folder. */
function StartApp(): AppProcess {
    const name = process.platform === "win32" ? `${_appName}${_windowsExtension}` : _appName;
    return spawn(Path.join(process.resourcesPath, name), [], { stdio: ["pipe", "pipe", "inherit"], windowsHide: true });
}

/** The frame in a line of the app's .NET process. Throws when the line holds no frame of an update or an answer. */
function FrameOf(line: string): IAppFrame {
    const value: unknown = JSON.parse(line);

    if (typeof value !== "object" || value === null || !("Kind" in value) || !("Text" in value)
        || (value.Kind !== "Update" && value.Kind !== "Answer") || typeof value.Text !== "string") {
        throw new Error(`The app's .NET process wrote the line ${line}, which is no frame of an update or an answer.`);
    }

    return { Kind: value.Kind, Text: value.Text };
}

/** The text that a message of IPC carries, which must be a string. */
function TextOf(message: unknown): string {
    if (typeof message !== "string") {
        throw new Error(`The page sent ${String(message)}, which is no text.`);
    }

    return message;
}

/**
 * The link between the page of the window and the app's .NET process. Hands the app each message of the page, holds
 * back each query until the app answers it and each update until the page takes them, and hands the page the rest.
 */
class AppLink {
    /** The app's .NET process. */
    private readonly _app: AppProcess;

    /** The page of the window. */
    private readonly _page: WebContents;

    /** The events of the queries that wait for their answers, the oldest first. */
    private readonly _queries: IpcMainEvent[] = [];

    /** The updates that wait until the page takes them. */
    private readonly _heldUpdates: string[] = [];

    /** Whether the page takes updates. */
    private _pageReady = false;

    /** Links the page to the app and reads each frame of the app. */
    public constructor(appProcess: AppProcess, page: WebContents) {
        this._app = appProcess;
        this._page = page;
        createInterface({ input: appProcess.stdout }).on("line", line => {
            this.Take(FrameOf(line));
        });
    }

    /** Hands the app a frame of the kind with the text. */
    public Write(kind: HostFrameKind, text: string): void {
        this._app.stdin.write(`${JSON.stringify({ Kind: kind, Text: text })}\n`);
    }

    /** Hands the app the query of the event, whose return value takes the answer once the app gives it. */
    public Ask(event: IpcMainEvent, query: string): void {
        this._queries.push(event);
        this.Write("Ask", query);
    }

    /** Hands the page the held updates and each later one. */
    public PageReady(): void {
        this._pageReady = true;
        this._heldUpdates.splice(0).forEach(update => {
            this._page.send(Channels.Update, update);
        });
    }

    /** Throws unless the event comes from the page of the window. */
    public CheckSender(event: IpcMainEvent): void {
        if (event.sender !== this._page) {
            throw new Error(`A message came from ${event.sender.getURL()}, which is not the page of the window.`);
        }
    }

    /** Hands the page an update, or holds it back until the page takes updates, and answers the oldest query. */
    private Take(frame: IAppFrame): void {
        switch (frame.Kind) {
            case "Update":
                if (this._pageReady) {
                    this._page.send(Channels.Update, frame.Text);
                } else {
                    this._heldUpdates.push(frame.Text);
                }

                break;
            case "Answer": {
                const query = this._queries.shift();

                if (query === undefined) {
                    throw new Error("The app's .NET process answered a query that the page did not ask.");
                }

                query.returnValue = frame.Text;
                break;
            }
        }
    }
}

/** Has the link carry each message of the page, and the window draw its buttons in the style of the page. */
function ListenToPage(link: AppLink, window: BrowserWindow): void {
    ipcMain.on(Channels.Report, (event, message: unknown) => {
        link.CheckSender(event);
        link.Write("Report", TextOf(message));
    });
    ipcMain.on(Channels.Ask, (event, message: unknown) => {
        link.CheckSender(event);
        link.Ask(event, TextOf(message));
    });
    ipcMain.on(Channels.Fail, (event, text: unknown) => {
        link.CheckSender(event);
        link.Write("Fail", TextOf(text));
    });
    ipcMain.on(Channels.Ready, event => {
        link.CheckSender(event);
        link.PageReady();
    });
    ipcMain.on(Channels.Restyle, (event, color: unknown, symbolColor: unknown, height: unknown) => {
        link.CheckSender(event);

        if (process.platform !== "darwin" && typeof height === "number") {
            window.setTitleBarOverlay({ color: TextOf(color), symbolColor: TextOf(symbolColor), height });
        }
    });
}

/** Prints each message of the page's console, and hands the app each error of it to log. */
function LogConsole(link: AppLink, page: WebContents): void {
    page.on("console-message", details => {
        const text = `${details.message} (${details.sourceId}:${String(details.lineNumber)})`;
        console.log(`Page ${details.level}: ${text}`);

        if (details.level === "error") {
            link.Write("Fail", text);
        }
    });
    page.on("render-process-gone", (...values) => {
        throw new Error(`The page's process ended: ${values[1].reason}`);
    });
}

/**
 * Sets the menu of the app, whose shortcuts Electron takes before the page: on macOS only the app and edit menus, so
 * that Command+Q and the clipboard keys work, and no menu elsewhere, so that every key reaches the page.
 */
function SetMenu(): void {
    Menu.setApplicationMenu(process.platform === "darwin"
        ? Menu.buildFromTemplate([{ role: "appMenu" }, { role: "editMenu" }])
        : null);
}

/** The window without a title bar, with the window buttons of the system over the page and the page's preload. */
function CreateWindow(): BrowserWindow {
    return new BrowserWindow({
        width: _windowSize.Width,
        height: _windowSize.Height,
        titleBarStyle: "hidden",
        titleBarOverlay: true,
        webPreferences: { preload: Path.join(__dirname, _preloadFile), sandbox: false, spellcheck: false },
    });
}

/**
 * Starts the app's .NET process, then opens the window with the page once Electron is ready and links the page to the
 * app. Ends this process when the app's process ends, with its exit code, and ends the app's input when the window
 * closes.
 */
async function Start(): Promise<void> {
    const appProcess = StartApp();
    appProcess.on("exit", code => {
        app.exit(code ?? _failureCode);
    });
    await app.whenReady();
    SetMenu();
    const window = CreateWindow();
    const link = new AppLink(appProcess, window.webContents);
    ListenToPage(link, window);
    LogConsole(link, window.webContents);
    window.on("closed", () => {
        appProcess.stdin.end();
    });
    await window.loadFile(Path.join(__dirname, _pageFile));
}

/** Prints the error and ends this process with the failure code. */
function Fail(error: unknown): void {
    console.error(error);
    app.exit(_failureCode);
}

process.on("uncaughtException", Fail);
Start().catch(Fail);
