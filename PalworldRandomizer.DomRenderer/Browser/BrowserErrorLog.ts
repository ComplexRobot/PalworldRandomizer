import { ErrorLogEntryEnd } from "../Renderer/ErrorLogEntryEnd.ts";
import { ErrorLogKey } from "../Renderer/ErrorLogKey.ts";
import { ErrorOfEvent } from "../Renderer/ErrorOfEvent.ts";
import { ErrorText } from "../Renderer/ErrorText.ts";

/** The most characters that the log holds, which leave room for the settings in the same storage. */
const _maximumLogLength = 100_000;

/** The parts of the window of a page that the log uses. */
type LogPage = Pick<Window, "localStorage" | "addEventListener" | "removeEventListener">;

/** The present time in UTC, as an entry of the log tells it. */
function Time(): string {
    return new Date().toISOString().replace(/T(.+)\..+$/, " $1Z");
}

/** The error log of the browser app, one text in the local storage of the page. */
export class BrowserErrorLog {
    /** The window of the page. */
    private readonly _page: LogPage;

    /** Logs an error that no code caught. */
    private readonly LogError = (event: ErrorEvent): void => {
        this.AddError(ErrorOfEvent(event));
    };

    /** Logs the reason of a rejection that no code handled. */
    private readonly LogRejection = (event: PromiseRejectionEvent): void => {
        this.AddError(event.reason);
    };

    /** Keeps the window of the page. */
    public constructor(page: LogPage) {
        this._page = page;
    }

    /** Logs each error that no code of the page handles until the watch ends. */
    public Watch(): void {
        this._page.addEventListener("error", this.LogError);
        this._page.addEventListener("unhandledrejection", this.LogRejection);
    }

    /** Ends the watch. */
    public EndWatch(): void {
        this._page.removeEventListener("error", this.LogError);
        this._page.removeEventListener("unhandledrejection", this.LogRejection);
    }

    /** Adds an entry with the text of the error and its stack to the log. */
    public AddError(error: unknown): void {
        this.Add(ErrorText(error));
    }

    /**
     * Adds an entry with the text to the log: the time, the text on the next line and two empty lines. A full log drops
     * its oldest text. Writes the entry to the console when the browser refuses the storage.
     */
    public Add(text: string): void {
        const entry = `${Time()}\n${text}${ErrorLogEntryEnd}`;

        try {
            const log = `${this._page.localStorage.getItem(ErrorLogKey) ?? ""}${entry}`;
            this._page.localStorage.setItem(ErrorLogKey, log.slice(-_maximumLogLength));
        } catch (error: unknown) {
            console.error(`${String(error)}\n${entry}`);
        }
    }
}