import type { Browser } from "playwright-core";
import { RunBrowser } from "./RunBrowser.ts";

/** The browsers of the run. */
export class BrowserPool {
    /** Starts a browser. */
    private readonly _start: () => Promise<Browser>;

    /** The browsers that take pages. */
    private _browsers: readonly RunBrowser[];

    /** Starts as many browsers as the count says. */
    constructor(start: () => Promise<Browser>, count: number) {
        this._start = start;
        this._browsers = Array.from({ length: count }, () => new RunBrowser(start()));
    }

    /** The browser with the fewest pages, which gets one more. A new browser takes the place of each spent one. */
    Take(): RunBrowser {
        this._browsers = this._browsers.map(browser => browser.IsSpent ? new RunBrowser(this._start()) : browser);
        const [first, ...others] = this._browsers;

        if (first === undefined) {
            throw new Error("The run has no browser.");
        }

        const freest = others.reduce((least, browser) => browser.Pages < least.Pages ? browser : least, first);
        freest.Enter();
        return freest;
    }

    /** Ends each browser. */
    async End(): Promise<void> {
        await Promise.all(this._browsers.map(browser => browser.End()));
    }
}