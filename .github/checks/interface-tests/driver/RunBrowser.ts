import type { Browser } from "playwright-core";

/** One browser of the run, which can still be starting. */
export class RunBrowser {
    /** The browser once it started. */
    readonly Ready: Promise<Browser>;

    /** Whether no further page may open in it, because it ended, did not start or has a page that hangs. */
    private _isBroken = false;

    /** The number of pages in it, those that are still opening among them. */
    private _pages = 0;

    /** Whether a page was to open in it. */
    private _wasAsked = false;

    /** Settles when the browser ended, or is null before anyone ends it. */
    private _end: Promise<void> | null = null;

    /** Takes the browser that starts. */
    constructor(starting: Promise<Browser>) {
        this.Ready = starting;
        starting.then(browser => {
            browser.on("disconnected", () => {
                this._isBroken = true;
            });
        }, () => {
            this._isBroken = true;
        });
    }

    /**
     * Whether another browser has to take its place. One that did not start still gets the first page that asks for it,
     * so that its failure counts as a failed try.
     */
    get IsSpent(): boolean {
        return this._isBroken && this._wasAsked;
    }

    /** The number of pages in it. */
    get Pages(): number {
        return this._pages;
    }

    /** Counts a page that opens. */
    Enter(): void {
        this._wasAsked = true;
        this._pages++;
    }

    /** Counts a page that closed. A broken browser ends with its last page. */
    Leave(isBroken: boolean): void {
        this._pages--;
        this._isBroken ||= isBroken;

        if (this._isBroken && this._pages === 0) {
            this._end ??= this.Close();
        }
    }

    /** Ends the browser. */
    async End(): Promise<void> {
        this._end ??= this.Close();
        await this._end;
    }

    /** Closes the browser, and prints why that failed. One that did not start has nothing to close. */
    private async Close(): Promise<void> {
        await this.Ready.then(browser => browser.close(), () => undefined).catch((error: unknown) => {
            console.log(`A browser did not close: ${String(error)}`);
        });
    }
}