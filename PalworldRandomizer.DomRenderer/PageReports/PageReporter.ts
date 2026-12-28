import { ErrorOfEvent } from "../Renderer/ErrorOfEvent.ts";
import { ErrorText } from "../Renderer/ErrorText.ts";
import type { IContentsState } from "./IContentsState.ts";
import type { IControlState } from "./IControlState.ts";

/** The answer to an order: the state of the contents that the tests brought into the page. */
interface IContentsEvent extends IContentsState {
    /** The kind of the answer. */
    readonly Kind: "Contents";

    /** The number of the order. */
    readonly Order: number;
}

/** The answer to an order: the state of a control of the app. */
interface IControlEvent extends IControlState {
    /** The kind of the answer. */
    readonly Kind: "Control";

    /** The number of the order. */
    readonly Order: number;
}

/** What happened in the page, with the kind of the event in the field Kind. */
type PageEvent =
    | {
        /** The kind of the start of the page. */
        readonly Kind: "Started";

        /** Whether the page is cross-origin isolated. */
        readonly Isolated: boolean;
    }
    | {
        /** The kind of an event that tells no more than that it happened. */
        readonly Kind: "DotNetLoaded" | "FocusGained" | "FocusLost";
    }
    | {
        /** The kind of the press of a key. */
        readonly Kind: "KeyDown";

        /** The number of the press, counted from 1. */
        readonly Press: number;

        /** The code of the place of the key on the keyboard. */
        readonly Code: string;
    }
    | {
        /** The kind of the end of a press, when every listener of the page had it. */
        readonly Kind: "KeyDecided";

        /** The number of the press. */
        readonly Press: number;

        /** Whether the page canceled the press. */
        readonly Canceled: boolean;
    }
    | {
        /** The kind of the release of a key. */
        readonly Kind: "KeyUp";

        /** The code of the place of the key on the keyboard. */
        readonly Code: string;
    }
    | {
        /** The kind of the end of a change by which the browser remembers a game file for the next visit. */
        readonly Kind: "FileKept";

        /** The name of the game file. */
        readonly Name: string;
    }
    | {
        /** The kind of an error that the page met or the app logged. */
        readonly Kind: "Error";

        /** The text of the error. */
        readonly Text: string;
    }
    | {
        /** The kind of the answer to an order to tell the state of the page. */
        readonly Kind: "State";

        /** The number of the order. */
        readonly Order: number;

        /** The state in words. */
        readonly Text: string;
    }
    | {
        /** The kind of the answer to an order to save a text. */
        readonly Kind: "Saved";

        /** The number of the order. */
        readonly Order: number;
    }
    | IContentsEvent
    | IControlEvent;

/**
 * Reports to the platform tests what a page of the app sees: each keydown, whether the page canceled it, each keyup,
 * the keyboard focus, that .NET has loaded, that the browser has saved a game file for the next visit, uncaught errors,
 * unhandled rejections, the entries of the app's error log, the state of the contents that the tests brought into the
 * page, that of the controls of the app and that of the page itself. It only watches: it cancels no event, stops none
 * and changes nothing in the page. The tests alone load it, and no host publishes it.
 */
export class PageReporter {
    /** The window of the page. */
    private readonly _view: Window;

    /** Reads the app's error log. */
    private readonly _readErrorLog: () => string;

    /** Sends the text of a message to the tests. */
    private readonly _send: (message: string) => void;

    /** The time at which the page was loaded, read once, because Safari gives another time at a later read. */
    private readonly _load: number;

    /** The number of the last message. */
    private _sequence = 0;

    /** The number of the last keydown. */
    private _presses = 0;

    /** The length of the part of the error log that needs no report. */
    private _errorLogLength: number;

    /** Whether the page reported that .NET has loaded. */
    private _dotNetLoaded = false;

    /** Watches the page of the document and sends its messages through the call, the first one at once. */
    public constructor(document: Document, readErrorLog: () => string, send: (message: string) => void) {
        const view = document.defaultView;

        if (view === null) {
            throw new Error("The document has no window to watch.");
        }

        this._view = view;
        this._load = view.performance.timeOrigin;
        this._readErrorLog = readErrorLog;
        this._send = send;
        this._errorLogLength = readErrorLog().length;
        this.WatchKeys(view);
        this.WatchFocus(view);
        this.WatchErrors(view);
        this.Report({ Kind: "Started", Isolated: view.crossOriginIsolated });
    }

    /** Reports that .NET has loaded, the first time that loaded is true. */
    public ReportDotNet(loaded: boolean): void {
        if (loaded && !this._dotNetLoaded) {
            this._dotNetLoaded = true;
            this.Report({ Kind: "DotNetLoaded" });
        }
    }

    /** Reports that the browser has saved the game file of the name for the next visit. */
    public ReportKeptFile(name: string): void {
        this.Report({ Kind: "FileKept", Name: name });
    }

    /** Reports what the app added to its error log since the last call or the start. */
    public ReportLoggedErrors(): void {
        const log = this._readErrorLog();
        const added = log.slice(this._errorLogLength).trim();
        this._errorLogLength = log.length;

        if (added !== "") {
            this.Report({ Kind: "Error", Text: added });
        }
    }

    /** Reports the state of the contents that the tests brought into the page, as the answer to the order. */
    public ReportContents(order: number, state: IContentsState): void {
        this.Report({ Kind: "Contents", Order: order, ...state });
    }

    /** Reports the state of a control of the app, as the answer to the order. */
    public ReportControl(order: number, state: IControlState): void {
        this.Report({ Kind: "Control", Order: order, ...state });
    }

    /** Reports that a text is in the storage of the page, as the answer to the order. */
    public ReportSavedText(order: number): void {
        this.Report({ Kind: "Saved", Order: order });
    }

    /** Reports the state of the page in words, as the answer to the order. */
    public ReportState(order: number, text: string): void {
        this.Report({ Kind: "State", Order: order, Text: text });
    }

    /** Listens for keys on the window in the capture phase, before every listener of the page. */
    private WatchKeys(view: Window): void {
        const watching: AddEventListenerOptions = { capture: true, passive: true };
        view.addEventListener("keydown", event => {
            this.OnKeyDown(event);
        }, watching);
        view.addEventListener("keyup", event => {
            this.Report({ Kind: "KeyUp", Code: event.code });
        }, watching);
    }

    /** Listens for the focus of the window, not of its elements. A page that closes has lost the focus. */
    private WatchFocus(view: Window): void {
        view.addEventListener("focus", () => {
            this.Report({ Kind: "FocusGained" });
        });
        ["blur", "pagehide"].forEach(type => {
            view.addEventListener(type, () => {
                this.Report({ Kind: "FocusLost" });
            });
        });
    }

    /** Listens for uncaught errors and unhandled rejections, which the browser still logs. */
    private WatchErrors(view: Window): void {
        view.addEventListener("error", event => {
            this.Report({ Kind: "Error", Text: ErrorText(ErrorOfEvent(event)) });
        });
        view.addEventListener("unhandledrejection", event => {
            this.Report({ Kind: "Error", Text: `Unhandled rejection: ${ErrorText(event.reason)}` });
        });
    }

    /**
     * Reports a keydown at once, so that the tests know of it even when the browser then closes the page, and in the
     * next task, after every listener of the page ran, whether the page canceled it.
     */
    private OnKeyDown(event: KeyboardEvent): void {
        this._presses++;
        const press = this._presses;
        this.Report({ Kind: "KeyDown", Press: press, Code: event.code });
        this._view.setTimeout(() => {
            this.Report({ Kind: "KeyDecided", Press: press, Canceled: event.defaultPrevented });
        });
    }

    /** Sends the event as the next message of this load of the page. */
    private Report(event: PageEvent): void {
        this._sequence++;
        this._send(JSON.stringify({ Load: this._load, Sequence: this._sequence, ...event }));
    }
}