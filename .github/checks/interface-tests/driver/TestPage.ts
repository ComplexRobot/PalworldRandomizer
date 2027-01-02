import type { Browser, CDPSession, ConsoleMessage, Page } from "playwright-core";
import type { BrowserName } from "../../host-questions/BrowserName.ts";
import { Within } from "../../host-questions/Within.ts";
import { Finger } from "./Finger.ts";
import type { ILateError } from "./ILateError.ts";
import type { IListedTest } from "./IListedTest.ts";
import type { IPageTests } from "./IPageTests.ts";
import type { ITestEnd } from "./ITestEnd.ts";
import { OpenLimit } from "./OpenLimit.ts";
import type { PageRequest } from "./PageRequest.ts";
import { ReadReader } from "./ReadReader.ts";
import { SendInput } from "./SendInput.ts";
import { StepMark } from "./StepMark.ts";

declare global {
    /** What the page and its driver offer each other. */
    interface Window {
        /** The tests of the page, once its script ran. */
        readonly PageTests?: IPageTests;

        /** Hands the driver a request, and settles with its answer. */
        AskDriver(request: PageRequest): Promise<unknown>;
    }
}

/** The milliseconds after which a test counts as failed. The steps in it have a shorter limit of their own. */
const _testLimit = 20_000;

/** The milliseconds after which a picture of the page that is not ready yet is left out. */
const _pictureLimit = 20_000;

/** Parts of the messages that say nothing about the app: made-up errors and an advice of Firefox on scrolling. */
const _allowedParts: readonly string[] = ["made-up", "scroll-linked positioning effect"];

/** The start of a note about a message on the console. */
const _consoleNote = "console: ";

/** A page of an engine that runs tests, one after the other. */
export class TestPage {
    /** The page of Playwright. */
    private readonly _page: Page;

    /** The session of the DevTools protocol, or null in the other engines. */
    private readonly _session: CDPSession | null;

    /** The finger on the page, or null in the other engines. */
    private readonly _finger: Finger | null;

    /** What went wrong in the page beside the steps of the present test. */
    private readonly _notes: string[] = [];

    /** The errors that came between two tests. */
    private readonly _late: ILateError[] = [];

    /** The names of the tests that ran, the present one among them. */
    private readonly _tests: string[] = [];

    /** The step that began last. */
    private _step = "";

    /** Whether the page no longer answers. */
    private _isBroken = false;

    /** Whether Playwright takes a picture, for which it adds a style that WebKit then refuses with a message. */
    private _isPictured = false;

    /** Takes the page and the session, and listens to the page. */
    private constructor(page: Page, session: CDPSession | null) {
        this._page = page;
        this._session = session;
        this._finger = session === null ? null : new Finger(session);
        page.on("pageerror", error => {
            this.Note(`error of the page: ${error.stack ?? String(error)}`);
        });
        page.on("console", message => {
            this.NoteConsole(message);
        });
        page.on("crash", () => {
            this.Note("the page crashed");
        });
    }

    /** Opens a page at the address in a new context of the browser, with or without a touch screen. */
    static async Open(engine: BrowserName, browser: Browser, address: string, hasTouch: boolean): Promise<TestPage> {
        const context = await Within("a new context",
            browser.newContext({ viewport: { width: 1280, height: 800 }, hasTouch }), OpenLimit);
        const page = await Within("a new page", context.newPage(), OpenLimit);
        const session = engine === "chromium"
            ? await Within("a session of the DevTools protocol", context.newCDPSession(page), OpenLimit)
            : null;
        const opened = new TestPage(page, session);
        await Within("the way from the page to its driver",
            page.exposeFunction("AskDriver", (request: PageRequest) => opened.Answer(request)), OpenLimit);
        await page.goto(address, { timeout: OpenLimit });
        return opened;
    }

    /** Whether the page no longer answers. */
    get IsBroken(): boolean {
        return this._isBroken;
    }

    /** The names of the tests that ran before the present or the last one. */
    get Earlier(): readonly string[] {
        return this._tests.slice(0, -1);
    }

    /** The tests that the page holds. Fails when its script did not run. */
    List(): Promise<readonly IListedTest[]> {
        return Within("the list of the tests", this._page.evaluate(() => {
            if (window.PageTests === undefined) {
                throw new Error("The page has no tests.");
            }

            return window.PageTests.List;
        }));
    }

    /**
     * Runs the test, with its details if asked. What went wrong in the page beside its steps counts as a failure too,
     * and so does an error from the time before the first test. A page that no longer answers counts as one with an
     * error, because it cannot tell the late errors of the tests before.
     */
    async Run({ Name: name, HasErrors: hasErrors }: IListedTest, hasDetails: boolean): Promise<ITestEnd> {
        this.EndNotes();
        this._tests.push(name);
        this._step = "before the first one";
        const { Failure: failure, HasError: hasError, ...end } = await Within("the test",
            this._page.evaluate(async ([test, isDetailed]) => {
                if (window.PageTests === undefined) {
                    throw new Error("The page has no tests.");
                }

                return window.PageTests.Run(test, isDetailed);
            }, [name, hasDetails] as const), _testLimit).catch((error: unknown): ITestEnd => {
            this._isBroken = true;
            return { Failure: `${String(error)}\n${StepMark}${this._step}`, HasError: true, Starts: 1 };
        });
        const notes = this._notes.splice(0).filter(note => !hasErrors || !note.startsWith(_consoleNote));
        const all = [...failure === null ? [] : [failure], ...notes];
        return { ...end, Failure: all.length === 0 ? null : all.join("\n"), HasError: hasError || notes.length > 0 };
    }

    /** Saves a picture of the page, unless the page no longer answers. */
    async Picture(path: string): Promise<void> {
        if (!this._isBroken) {
            this._isPictured = true;
            await this._page.screenshot({ path, caret: "initial", timeout: _pictureLimit }).catch((error: unknown) => {
                console.log(`No picture of the page: ${String(error)}`);
            });
            this._isPictured = false;
        }
    }

    /** Closes the page with its context, and gives the errors that came after the end of a test. */
    async Close(): Promise<readonly ILateError[]> {
        const logged = this._isBroken ? {} : await Within("the look for late errors",
            this._page.evaluate(() => window.PageTests?.LateErrors() ?? {})).catch((error: unknown) => {
            this.Note(String(error));
            return {};
        });
        await Within("the end of a page", this._page.context().close()).catch((error: unknown) => {
            this._isBroken = true;
            console.log(String(error));
        });
        this.EndNotes();
        const late = [...this._late, ...Object.entries(logged).map(([name, text]) =>
            ({ Name: name, Others: [], Text: `The app logged an error after the end of the test: ${String(text)}` }))];
        const rest = this._notes.splice(0);
        return rest.length === 0 ? late : [...late, { Name: null, Others: [], Text: rest.join("\n") }];
    }

    /** Hands the notes since the end of the last test to that test. Those before the first test wait for it. */
    private EndNotes(): void {
        const last = this._tests.at(-1);

        if (last !== undefined && this._notes.length > 0) {
            const text = `After the end of the test: ${this._notes.splice(0).join("\n")}`;
            this._late.push({ Name: last, Others: this.Earlier, Text: text });
        }
    }

    /** Does what the test in the page asks. */
    private async Answer(request: PageRequest): Promise<unknown> {
        switch (request.Kind) {
            case "Gesture":
                await Promise.all(request.Inputs.map(input =>
                    SendInput(this._page, this._session, this._finger, input)));
                return null;
            case "Size":
                await this._page.setViewportSize({ width: request.Width, height: request.Height });
                return null;
            case "Contrast":
                await this._page.emulateMedia({ forcedColors: request.IsOn ? "active" : "none" });
                return null;
            case "TextSize":
                await this._session?.send("Page.setFontSizes", { fontSizes: { standard: request.Size } });
                return this._session !== null;
            case "Reader":
                return ReadReader(this._page, this._session);
        }
    }

    /** Keeps the note for the present test. */
    private Note(note: string): void {
        this._notes.push(note.slice(0, 600));
    }

    /** Keeps the step that the page tells, and an error or a warning of the console, unless a test made it up. */
    private NoteConsole(message: ConsoleMessage): void {
        const text = message.text();

        if (text.startsWith(StepMark)) {
            this._step = text.slice(StepMark.length);
            return;
        }

        if (!this._isPictured && ["error", "warning"].includes(message.type())
            && !_allowedParts.some(part => text.includes(part))) {
            this.Note(`${_consoleNote}${text}`);
        }
    }
}