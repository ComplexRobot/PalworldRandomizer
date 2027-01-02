import { mkdir } from "node:fs/promises";
import { join } from "node:path";
import type { BrowserName } from "../../host-questions/BrowserName.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import type { BrowserPool } from "./BrowserPool.ts";
import type { ILateError } from "./ILateError.ts";
import type { IListedTest } from "./IListedTest.ts";
import type { ITestEnd } from "./ITestEnd.ts";
import type { ITestResult } from "./ITestResult.ts";
import type { RunBrowser } from "./RunBrowser.ts";
import { TestPage } from "./TestPage.ts";
import { TestState } from "./TestState.ts";

/** The name of the check for an error on a page that ran no test. */
const _pageCheck = "a page opens and closes without an error";

/** An open page with its browser. */
interface IOpenPage {
    /** The page. */
    readonly Page: TestPage;

    /** The browser of the page. */
    readonly Browser: RunBrowser;
}

/** Runs the tests in an engine, and each failed one again. */
export class TestRun {
    /** The engine. */
    private readonly _engine: BrowserName;

    /** The browsers. */
    private readonly _browsers: BrowserPool;

    /** The number of pages that run tests beside the one that begins with the tests for a touch screen. */
    private readonly _pages: number;

    /** The address of the page. */
    private readonly _address: string;

    /** The folder for the pictures of failed tests. */
    private readonly _pictures: string;

    /** Whether the tests look at their small details too. */
    private _hasDetails = false;

    /** Whether the time of the run is over, so that no further try starts. */
    private _isOver = false;

    /** The tests with what became of them so far, by their names. */
    private readonly _states = new Map<string, TestState>();

    /** Creates the run in the browsers, with the address of the page and the folder for the pictures. */
    constructor(engine: BrowserName, browsers: BrowserPool, pages: number, address: string, pictures: string) {
        this._engine = engine;
        this._browsers = browsers;
        this._pages = pages;
        this._address = address;
        this._pictures = pictures;
    }

    /** What became of each test so far. */
    get Results(): readonly ITestResult[] {
        return [...this._states.values()].map(state => state.Result);
    }

    /**
     * Runs each test whose name holds the text, and then each failed one again alone, until it passes or no try is
     * left. Leaves the small details out unless asked, with the tests that have nothing else. Fails when no test is
     * left.
     */
    async Run(part: string, hasDetails: boolean): Promise<void> {
        this._hasDetails = hasDetails;
        const opening = Array.from({ length: this._pages }, () => this.Open(false));
        const touching = this.Open(true);
        let list: readonly IListedTest[];

        try {
            list = await this.ReadList([...opening, touching]);
        } catch (error) {
            // The results hold the check of the pages with each of its tries, which fails the run.
            console.log(String(error));
            return;
        }

        const states = list.filter(test => test.Engines.includes(this._engine) && test.Name.includes(part)
            && (hasDetails || !test.HasOnlyDetails)).map(test => new TestState(test.Name, test));

        if (states.length === 0) {
            throw new Error(`No test of ${String(list.length)} for this run has the text "${part}" in its name.`);
        }

        states.forEach(state => {
            this._states.set(state.Name, state);
        });
        const queue = states.filter(state => !state.NeedsTouch);
        const touches = states.filter(state => state.NeedsTouch);
        await Promise.all([...opening.map(page => this.Work(page, queue)),
            this.Work(touching, touches).then(() => queue.length === 0 ? null : this.Work(this.Open(false), queue))]);
        await this.Repeat();
    }

    /** Has no further try start. */
    Stop(): void {
        this._isOver = true;
    }

    /** Opens a page. A browser in which this fails gets no further page. */
    private Open(hasTouch: boolean): Promise<IOpenPage> {
        const browser = this._browsers.Take();
        const opening = browser.Ready.then(async ready => ({
            Page: await TestPage.Open(this._engine, ready, this._address, hasTouch), Browser: browser,
        })).catch((error: unknown) => {
            browser.Leave(true);
            throw error;
        });
        // Who waits for the page later gets the error. Until then nobody does, which would end the program.
        opening.catch(() => undefined);
        return opening;
    }

    /** The tests that the first open page holds. Fails when no page tells them in any try, and keeps the tries. */
    private async ReadList(opening: readonly Promise<IOpenPage>[]): Promise<readonly IListedTest[]> {
        const state = new TestState(_pageCheck, null);
        let page = Promise.any(opening);

        while (state.TryNumber <= MostTries && !this._isOver) {
            try {
                const list = await (await page).Page.List();

                if (state.NeedsTry) {
                    state.End(null, 0, 0);
                    this._states.set(state.Name, state);
                }

                return list;
            } catch (error) {
                const errors: readonly unknown[] = error instanceof AggregateError ? error.errors : [error];
                state.End(errors.map(String).join("\n"), 0, 0);
                page = this.Open(false);
            }
        }

        this._states.set(state.Name, state);
        throw new Error("No page told its tests.");
    }

    /** Runs the tests of the queue on the page until none is left. A failed test takes its page with it. */
    private async Work(first: Promise<IOpenPage>, queue: TestState[]): Promise<void> {
        let page: Promise<IOpenPage> | null = first;

        for (let state = queue.shift(); state !== undefined && !this._isOver; state = queue.shift()) {
            const opening: Promise<IOpenPage> = page ?? this.Open(state.NeedsTouch);
            const kept: IOpenPage | null = await this.Try(state, opening, false);
            page = kept === null ? null : Promise.resolve(kept);
        }

        if (page !== null) {
            await page.then(open => this.Leave(open), (error: unknown) => {
                this.TakeLate([{ Name: null, Others: [], Text: String(error) }]);
            });
        }
    }

    /** Runs each failed test again on a page of its own, until it passes or no try is left. */
    private async Repeat(): Promise<void> {
        for (let state = this.NextFailed(); state !== undefined; state = this.NextFailed()) {
            await this.Try(state, this.Open(state.NeedsTouch), true);

            if (state.PassedAlone) {
                this.FailSuspects(state);
            }
        }
    }

    /** The next test that failed in its last try and has another one left, unless the time of the run is over. */
    private NextFailed(): TestState | undefined {
        return this._isOver ? undefined : [...this._states.values()].find(state => state.NeedsTry);
    }

    /** Makes a failed try of each test that can have caused the error of the test, which passed alone. */
    private FailSuspects(state: TestState): void {
        state.Suspects.forEach(name => {
            const suspect = this._states.get(name);

            if (suspect?.PassedAtOnce === true) {
                suspect.FailLast(
                    `This test ran on the page on which "${state.Name}" then failed: ${state.FirstFailure}`);
            }
        });
    }

    /**
     * Runs the test once on the page. Gives the page back when it can take another test. A page that does not open and
     * a test without an end are each a failed try.
     */
    private async Try(state: TestState, opening: Promise<IOpenPage>, isAlone: boolean): Promise<IOpenPage | null> {
        const start = performance.now();
        const number = state.TryNumber;
        state.Begin();
        let open: IOpenPage | null = null;
        let end: ITestEnd = { Failure: null, HasError: false, Starts: 0 };

        try {
            open = await opening;
            end = state.Test === null ? end : await open.Page.Run(state.Test, this._hasDetails);
        } catch (error) {
            end = { ...end, Failure: `No page opened: ${String(error)}` };
        }

        if (open !== null && end.HasError) {
            state.AddSuspects(open.Page.Earlier);
        }

        state.End(end.Failure, performance.now() - start, end.Starts);

        if (open === null || end.Failure === null && !isAlone) {
            return open;
        }

        if (end.Failure !== null) {
            await mkdir(this._pictures, { recursive: true });
            const file = `${this._engine} ${state.Name} ${String(number)}`.replaceAll(/\W+/g, "-");
            await open.Page.Picture(join(this._pictures, `${file}.png`));
        }

        await this.Leave(open);
        return null;
    }

    /** Closes the page, and takes the errors that came after the end of a test on it. */
    private async Leave({ Page: page, Browser: browser }: IOpenPage): Promise<void> {
        const late = await page.Close();
        browser.Leave(page.IsBroken);
        this.TakeLate(late);
    }

    /** Makes a failed try of the test of each error. An error on a page without a test gets a check of its own. */
    private TakeLate(errors: readonly ILateError[]): void {
        errors.forEach(({ Name: name, Others: others, Text: text }) => {
            const state = this._states.get(name ?? _pageCheck);

            if (state === undefined) {
                const added = new TestState(_pageCheck, null);
                this._states.set(added.Name, added);
                added.End(text, 0, 0);
            } else {
                state.FailLast(text);
                state.AddSuspects(others);
            }
        });
    }
}