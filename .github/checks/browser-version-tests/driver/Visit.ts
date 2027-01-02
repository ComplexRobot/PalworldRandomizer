import type { BrowserContext, CDPSession, FileChooser, Locator, Page } from "playwright-core";
import { ErrorText } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import { Within } from "../../host-questions/Within.ts";
import type { Details } from "../../test-report/Details.ts";
import { PageNames } from "../page/PageNames.ts";
import type { DragStep } from "./DragStep.ts";
import { SortedJson } from "./SortedJson.ts";
import { StepFailure } from "./StepFailure.ts";

/** The milliseconds after which a step counts as failed. */
const _stepLimit = 15_000;

/** The number of frames in a row without a new file after which the page counts as idle. */
const _quietFrames = 30;

/** The milliseconds between two looks at the page. */
const _lookMilliseconds = 10;

/** The copy of files, by the number of the DevTools protocol. */
const _copyOperation = 1;

/** What Playwright says when the page went to another document during a look. */
const _leftDocument = /context was destroyed|navigation|Cannot find context/i;

/** The middle of the element in the window. Fails with the step when the page has no such element. */
async function MiddleOf(step: string, element: Locator): Promise<Pick<DOMPointReadOnly, "x" | "y">> {
    const box = await element.boundingBox();

    if (box === null) {
        throw new StepFailure(step, element.toString(), "no such element on the page");
    }

    return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
}

/** The page of a test, on which the user visits the app: its documents, its input and the waits for a state. */
export class Visit {
    /** The page. */
    public readonly Page: Page;

    /** The address of the app. */
    public readonly Address: string;

    /** The small details of the test. */
    public readonly Details: Details;

    /** The errors that no code of the page caught. */
    private readonly _errors: string[] = [];

    /** The warnings and errors in the console. */
    private readonly _console: string[] = [];

    /** Whether each document so far was cross-origin isolated. */
    private readonly _loads: boolean[] = [];

    /** The addresses that the page asked for outside of the app. */
    private readonly _outsideRequests: string[] = [];

    /** The step that began last. */
    private _lastStep = "open the page";

    /** The session of the DevTools protocol, or null in the other engines. */
    private readonly _session: CDPSession | null;

    /** Takes the page and listens to it. */
    private constructor(page: Page, address: string, session: CDPSession | null, details: Details) {
        this.Page = page;
        this.Address = address;
        this.Details = details;
        this._session = session;
        page.on("pageerror", error => {
            this._errors.push(ErrorText(error));
        });
        page.on("crash", () => {
            this._errors.push("The page crashed.");
        });
        page.on("console", message => {
            const text = message.text();

            if (text.startsWith(PageNames.LoadMark)) {
                this._loads.push(text.endsWith("true"));
            } else if (["warning", "error"].includes(message.type())) {
                this._console.push(text);
            }
        });
        page.context().on("request", request => {
            if (!["data:", "blob:", address].some(start => request.url().startsWith(start))) {
                this._outsideRequests.push(request.url());
            }
        });
    }

    /** Opens a page in the profile for a visit of the address. */
    public static async Open(context: BrowserContext, address: string, isChromium: boolean,
        details: Details): Promise<Visit> {
        const page = context.pages()[0] ?? await context.newPage();
        page.setDefaultTimeout(_stepLimit);
        return new Visit(page, address, isChromium ? await context.newCDPSession(page) : null, details);
    }

    /** The errors that no code of the page caught. */
    public get Errors(): readonly string[] {
        return this._errors;
    }

    /** The warnings and errors in the console. */
    public get Console(): readonly string[] {
        return this._console;
    }

    /** Whether each document so far was cross-origin isolated. */
    public get Loads(): readonly boolean[] {
        return this._loads;
    }

    /** The addresses that the page asked for outside of the app. */
    public get OutsideRequests(): readonly string[] {
        return this._outsideRequests;
    }

    /** The step that began last, for a test that stands still. */
    public get LastStep(): string {
        return this._lastStep;
    }

    /** Whether a test can drop files on the page. */
    public get CanDrop(): boolean {
        return this._session !== null;
    }

    /** Whether the browser remembers the files of a page until the next visit, which only Chromium does. */
    public get RemembersFiles(): boolean {
        return this._session !== null;
    }

    /** The session of the DevTools protocol. Fails in the engines other than Chromium. */
    public get Session(): CDPSession {
        if (this._session === null) {
            throw new Error("Only Chromium takes commands of the DevTools protocol.");
        }

        return this._session;
    }

    /** Visits the app and waits until it runs. */
    public async Start(): Promise<void> {
        await this.Page.goto(this.Address);
        await this.WaitForApp("open the app");
    }

    /** Loads the page again as the user does, also without the cache and the service worker, and waits for the app. */
    public async Reload(isHard = false): Promise<void> {
        await this.Page.evaluate(() => {
            document.documentElement.dataset.beforeReload = "";
        });

        if (isHard) {
            await this.Session.send("Page.reload", { ignoreCache: true });
        } else {
            await this.Page.reload().catch((error: unknown) => {
                throw new StepFailure("reload the page", "a page that loads", String(error));
            });
        }

        await this.WaitForApp(isHard ? "reload the page without the cache" : "reload the page");
    }

    /** Waits until the splash is closed and a button of the app takes input in a new document. */
    public async WaitForApp(step: string): Promise<void> {
        await this.Shows(step, () => ({
            IsNew: document.documentElement.dataset.beforeReload === undefined,
            IsSplashClosed: document.querySelector(".splash.splash-close") !== null,
            HasButtons: [...document.querySelectorAll<HTMLButtonElement>("#app button")].some(button =>
                !button.disabled && button.closest("[inert]") === null && button.getClientRects().length > 0),
        }), { IsNew: true, IsSplashClosed: true, HasButtons: true });
    }

    /** Waits until .NET runs and takes calls. */
    public async RunsDotNet(step: string): Promise<void> {
        await this.Shows(`${step}: .NET runs`, () => window.StartedDotNet !== undefined, true);
    }

    /**
     * Waits until read gives the expected value in the page. Fails with the step and what read gives at the end. The
     * function runs in the page and uses nothing but its argument.
     */
    public async Shows<Value, Input>(step: string, read: (input: Input) => Value | Promise<Value>, expected: unknown,
        input?: Input): Promise<void> {
        await this.Until(step, expected, milliseconds => this.Read(read, expected, milliseconds, input));
    }

    /** Looks at a small detail, which differs when read does not soon give the expected value in the page. */
    public async Detail(name: string, read: () => unknown, expected: unknown): Promise<void> {
        await this.Details.Look(name, null, limit =>
            this.Until(name, expected, milliseconds => this.Read(read, expected, milliseconds), limit));
    }

    /**
     * Looks again and again until the look gives the JSON of the expected value. Fails with the step and the last look
     * at the limit. Each look gets the milliseconds that are left, and may meet a page that goes to another document.
     */
    public async Until(step: string, expected: unknown, look: (milliseconds: number) => Promise<string>,
        limit = _stepLimit): Promise<void> {
        this._lastStep = step;
        const wanted = SortedJson(expected);
        const end = performance.now() + limit;

        for (;;) {
            const shown = await this.Look(() => look(end - performance.now()));

            if (shown === wanted) {
                return;
            }

            if (performance.now() > end) {
                throw new StepFailure(step, expected, shown === null ? "a page that loads" : JSON.parse(shown));
            }

            await new Promise(resolve => setTimeout(resolve, _lookMilliseconds));
        }
    }

    /** Fails with the step unless the value is the expected one. */
    public Holds(step: string, value: unknown, expected: unknown): void {
        if (SortedJson(value) !== SortedJson(expected)) {
            throw new StepFailure(step, expected, value);
        }
    }

    /**
     * Waits until the page had idle time in as many frames in a row, during which no further file arrived. A file that
     * the server holds back does not count.
     */
    public async BecomesIdle(quietFrames = _quietFrames): Promise<void> {
        this._lastStep = `wait for an idle page after: ${this._lastStep}`;
        await this.Page.evaluate(async frames => {
            for (let quiet = 0, files = -1; quiet < frames;) {
                const idle = new Promise(resolve => {
                    requestIdleCallback(resolve);
                }).then(() => true);

                // Chromium can give no idle time to a page that draws nothing, so the page asks for frames until then.
                while (!await Promise.race([idle, new Promise(requestAnimationFrame).then(() => false)])) {
                    // The next frame follows.
                }

                const { length } = performance.getEntriesByType("resource");
                quiet = length === files ? quiet + 1 : 0;
                files = length;
            }
        }, quietFrames);
    }

    /** Has the page meet an error that no code catches. The app logs it and shows it. */
    public async MeetError(message: string): Promise<void> {
        await this.Page.evaluate(text => {
            dispatchEvent(new ErrorEvent("error", { error: new Error(text), message: text }));
        }, message);
    }

    /** Gives the page the size and the touch screen of an upright phone. Only Chromium has the command for it. */
    public async BecomePhone(): Promise<void> {
        await this.Page.setViewportSize({ width: 360, height: 696 });
        await this.Session.send("Emulation.setTouchEmulationEnabled", { enabled: true });
    }

    /** Taps the middle of the element with a finger, once it stands still and nothing covers it. */
    public async Tap(element: Locator): Promise<void> {
        await element.click({ trial: true });
        await this.Session.send("Input.dispatchTouchEvent",
            { type: "touchStart", touchPoints: [await MiddleOf("tap", element)] });
        await this.Session.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    }

    /** Clicks the button and gives the ordinary dialog for a file that it opens. */
    public async OpenDialog(button: Locator): Promise<FileChooser> {
        const { promise: opened, resolve } = Promise.withResolvers<FileChooser>();
        this.Page.once("filechooser", resolve);

        try {
            await button.click();
            return await Within(`the dialog after a click on ${button.toString()}`, opened, _stepLimit);
        } finally {
            this.Page.off("filechooser", resolve);
        }
    }

    /** Drags the files over the middle of the element, by these steps. Only Chromium lets a test do so. */
    public async Drag(selector: string, paths: readonly string[], ...steps: readonly DragStep[]): Promise<void> {
        this._lastStep = `drag files over ${selector} after: ${this._lastStep}`;
        const middle = await MiddleOf("drag files", this.Page.locator(selector).first());

        for (const type of steps) {
            await this.Session.send("Input.dispatchDragEvent", {
                type, ...middle, data: { items: [], files: [...paths], dragOperationsMask: _copyOperation },
            });
        }
    }

    /** The JSON of what read gives in the page, once it is the expected value or the milliseconds are over. */
    private async Read<Value, Input>(read: (input: Input) => Value | Promise<Value>, expected: unknown,
        milliseconds: number, input?: Input): Promise<string> {
        const call = `(${read.toString()})(${JSON.stringify(input)})`;
        return this.Page.evaluate<string>(`(async () => {
            const end = performance.now() + ${String(milliseconds)};

            for (;;) {
                const value = await Promise.resolve().then(() => ${call}).catch(String);
                const shown = (${SortedJson.toString()})(value ?? null);

                if (shown === ${JSON.stringify(SortedJson(expected))} || performance.now() > end) {
                    return shown;
                }

                await new Promise(resolve => setTimeout(resolve, ${String(_lookMilliseconds)}));
            }
        })()`);
    }

    /** What the look gives, or null when the page went to another document meanwhile. */
    private async Look(look: () => Promise<string>): Promise<string | null> {
        try {
            return await look();
        } catch (error: unknown) {
            if (error instanceof Error && _leftDocument.test(error.message)) {
                return null;
            }

            throw error;
        }
    }
}