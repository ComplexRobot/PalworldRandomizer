import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { NewWindow } from "../RendererTests/NewWindow.ts";
import type { IContentsState } from "./IContentsState.ts";
import type { IControlState } from "./IControlState.ts";
import { PageReporter } from "./PageReporter.ts";

/** The code of the key that the tests press. */
const _code = "KeyT";

/** The members of the message, which must be the text of a JSON object. */
function MembersOf(message: string): Readonly<Record<string, unknown>> {
    const members: unknown = JSON.parse(message);
    Assert.ok(typeof members === "object" && members !== null);
    return Object.fromEntries<unknown>(Object.entries(members));
}

/** A page with a reporter, with the messages that the reporter sent and an error log that the test writes. */
class WatchedPage {
    /** The window of the page. */
    public readonly Window: jsdom.DOMWindow;

    /** The app's error log. */
    public ErrorLog = "an entry of an earlier load\n\n\n";

    /** The reporter. */
    public readonly Reporter: PageReporter;

    /** The messages that the reporter sent, in their order. */
    private readonly _sent: string[] = [];

    /** The time at which the page was loaded, as the page gives it at the start of the reporter. */
    private readonly _load: number;

    /** Makes the page and starts the reporter in it. The page then gives another time of its load, as Safari does. */
    public constructor() {
        this.Window = NewWindow();
        Object.defineProperty(this.Window, "crossOriginIsolated", { value: true });
        this.Reporter = new PageReporter(this.Window.document, () => this.ErrorLog, message => {
            this._sent.push(message);
        });
        this._load = this.Window.performance.timeOrigin;
        Object.defineProperty(this.Window.performance, "timeOrigin", { value: this._load + 1 });
    }

    /** Raises the key event on the body, and returns whether its default action was canceled. */
    public Key(type: "keydown" | "keyup"): boolean {
        const event = new this.Window.KeyboardEvent(type, { code: _code, bubbles: true, cancelable: true });
        return !this.Window.document.body.dispatchEvent(event);
    }

    /** Raises a plain event of the type on the window. */
    public Raise(type: string): void {
        this.Window.dispatchEvent(new this.Window.Event(type));
    }

    /** Waits until the tasks that the page has set so far ran. */
    public async Settle(): Promise<void> {
        await new Promise<void>(resolve => {
            this.Window.setTimeout(() => {
                resolve();
            });
        });
    }

    /** The events of the messages after the first, all of which must name one load and be numbered from 1 up. */
    public Events(): readonly unknown[] {
        const messages = this._sent.map(MembersOf);
        Assert.deepEqual(messages.map(message => [message.Load, message.Sequence]),
            [...messages.keys()].map(index => [this._load, index + 1]));
        const events = messages.map(message => Object.fromEntries(Object.entries(message)
            .filter(([name]) => name !== "Load" && name !== "Sequence")));
        Assert.deepEqual(events[0], { Kind: "Started", Isolated: true });
        return events.slice(1);
    }
}

await test("a keydown is reported at once, and once every listener ran whether the page canceled it", async () => {
    const page = new WatchedPage();
    Assert.equal(page.Key("keydown"), false);
    Assert.deepEqual(page.Events(), [{ Kind: "KeyDown", Press: 1, Code: _code }]);
    await page.Settle();
    page.Window.document.addEventListener("keydown", event => {
        event.preventDefault();
        event.stopImmediatePropagation();
    }, true);
    Assert.equal(page.Key("keydown"), true);
    Assert.equal(page.Key("keyup"), false);
    await page.Settle();
    Assert.deepEqual(page.Events(), [
        { Kind: "KeyDown", Press: 1, Code: _code },
        { Kind: "KeyDecided", Press: 1, Canceled: false },
        { Kind: "KeyDown", Press: 2, Code: _code },
        { Kind: "KeyUp", Code: _code },
        { Kind: "KeyDecided", Press: 2, Canceled: true },
    ]);
});

await test("the focus of the window is reported, a closed page has lost it, and the focus of an element is not", () => {
    const page = new WatchedPage();
    const document = page.Window.document;
    const textBox = document.createElement("input");
    document.body.append(textBox);
    textBox.focus();
    textBox.blur();
    Assert.deepEqual(page.Events(), []);
    ["blur", "focus", "pagehide"].forEach(type => {
        page.Raise(type);
    });
    Assert.deepEqual(page.Events(), [{ Kind: "FocusLost" }, { Kind: "FocusGained" }, { Kind: "FocusLost" }]);
});

await test("an uncaught error and an unhandled rejection are reported with their message and their stack", () => {
    const page = new WatchedPage();
    const error = new TypeError("tab is undefined");
    error.stack = "OnHover@strip.js:1:2";
    const rejection: Partial<PromiseRejectionEvent> = { reason: "no runtime" };
    page.Window.dispatchEvent(new page.Window.ErrorEvent("error", { error, message: error.message }));
    page.Window.dispatchEvent(Object.assign(new page.Window.Event("unhandledrejection"), rejection));
    Assert.deepEqual(page.Events(), [
        { Kind: "Error", Text: "TypeError: tab is undefined\nOnHover@strip.js:1:2" },
        { Kind: "Error", Text: "Unhandled rejection: no runtime" },
    ]);
});

await test("the state of the contents of the tests is reported with the number of the order that it answers", () => {
    const page = new WatchedPage();
    const state: IContentsState = { Shown: true, Text: "one", Selected: "", Right: 0, Down: 1.5, Focused: "body" };
    page.Reporter.ReportContents(7, state);
    Assert.deepEqual(page.Events(), [{ Kind: "Contents", Order: 7, ...state }]);
});

await test("the state of a control and a saved text are reported with the number of the order that they answer", () => {
    const page = new WatchedPage();
    const state: IControlState = {
        Count: 1, Value: "4", Selected: "", Disabled: false, Focused: true, Reachable: true, Left: 1.5, Top: 2,
        Width: 30, Height: 20, PageWidth: 800,
    };
    page.Reporter.ReportControl(7, state);
    page.Reporter.ReportSavedText(8);
    Assert.deepEqual(page.Events(), [{ Kind: "Control", Order: 7, ...state }, { Kind: "Saved", Order: 8 }]);
});

await test("the state of the page is reported with the number of the order that it answers", () => {
    const page = new WatchedPage();
    page.Reporter.ReportState(8, "The browser drew 60 frames.");
    Assert.deepEqual(page.Events(), [{ Kind: "State", Order: 8, Text: "The browser drew 60 frames." }]);
});

await test("the end of the loading of .NET is reported once", () => {
    const page = new WatchedPage();
    page.Reporter.ReportDotNet(false);
    Assert.deepEqual(page.Events(), []);
    page.Reporter.ReportDotNet(true);
    page.Reporter.ReportDotNet(true);
    Assert.deepEqual(page.Events(), [{ Kind: "DotNetLoaded" }]);
});

await test("a game file that the browser has saved is reported by its name", () => {
    const page = new WatchedPage();
    page.Reporter.ReportKeptFile("Archive");
    Assert.deepEqual(page.Events(), [{ Kind: "FileKept", Name: "Archive" }]);
});

await test("each addition to the app's error log is reported once, and what it held before the start is not", () => {
    const page = new WatchedPage();
    page.Reporter.ReportLoggedErrors();
    Assert.deepEqual(page.Events(), []);
    page.ErrorLog += "System.InvalidOperationException: no page\n\n\n";
    page.Reporter.ReportLoggedErrors();
    page.Reporter.ReportLoggedErrors();
    Assert.deepEqual(page.Events(), [{ Kind: "Error", Text: "System.InvalidOperationException: no page" }]);
});