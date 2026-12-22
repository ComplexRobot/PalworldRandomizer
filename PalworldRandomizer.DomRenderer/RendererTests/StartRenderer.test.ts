import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { NextFrame, UIShownEvent } from "../Renderer/Splash.ts";
import { StartRenderer } from "../Renderer/StartRenderer.ts";
import { NewWindow } from "./NewWindow.ts";
import { Messages, PrimaryButton, Update } from "./TestPage.ts";

/** The class that closes the splash. */
const _splashCloseClass = "splash-close";

/** A window that shows the button 2, whose text is 1. */
const _buttonWindow = [
    { Kind: "MakeText", Node: 1, Role: "Plain" },
    { Kind: "MakeButton", Node: 2, Role: "FlatButton", Content: 1, ActivatesOnPress: false },
    { Kind: "MakeWindow", Node: 3, Content: 2 },
] as const;

/** A tab strip without entries, which waits for its first entry and its place. */
const _busyStripWindow = [
    { Kind: "MakeText", Node: 1, Role: "Plain" },
    { Kind: "MakeText", Node: 2, Role: "Plain" },
    { Kind: "MakeStrip", Node: 3, Leading: 1, Trailing: 2 },
    { Kind: "MakeWindow", Node: 4, Content: 3 },
] as const;

/** The operations that give the strip of the busy window its one entry and the place of that entry. */
const _placedEntry = [
    { Kind: "MakeText", Node: 5, Role: "Plain" },
    { Kind: "MakeStripEntry", Node: 6, Content: 5 },
    { Kind: "SetEntries", Node: 3, Entries: [6] },
    {
        Kind: "SetPlaces", Node: 3, Height: 0, TrailingLeft: 0,
        Places: [{ Node: 6, Left: 0, Top: 0, Width: 0, Height: 0 }],
    },
] as const;

/** A resize observer for jsdom, which lays out nothing, that never tells of a new size. */
class IdleResizeObserver implements ResizeObserver {
    /** The elements that the observer observes. */
    private readonly _observed = new Set<Element>();

    /** Starts to observe the element. */
    public observe(target: Element): void {
        this._observed.add(target);
    }

    /** Stops observing the element. */
    public unobserve(target: Element): void {
        this._observed.delete(target);
    }

    /** Stops observing every element. */
    public disconnect(): void {
        this._observed.clear();
    }
}

/** The operation that sets an input policy which names the press of the key with Control. */
function PolicyOf(key: string): unknown {
    return {
        Kind: "SetInputPolicy",
        KeyPresses: [{ Key: key, Modifiers: ["Control"] }],
        PointerButtons: [],
        TextDroppingModifiers: ["Control", "Command"],
        TextKeepingModifiers: ["Alt"],
    };
}

/** The report of a press of the key with Control. */
function ControlPress(key: string, defaultCanceled: boolean): unknown {
    return { Kind: "KeyPressed", Key: key, Modifiers: ["Control"], DefaultCanceled: defaultCanceled };
}

/**
 * The shared page with its mount element and its splash, and the renderer that StartRenderer started in it, with the
 * messages and the errors that the renderer handed its bridge.
 */
class StartedPage {
    /** The window of the document. */
    public readonly Window: jsdom.DOMWindow;

    /** The mount element of the page. */
    public readonly Mount: HTMLElement;

    /** The splash of the page. */
    public readonly Splash: HTMLElement;

    /** The report messages that the renderer sent, in their order. */
    public readonly Sent: string[] = [];

    /** The texts of the errors that the renderer handed the sink, in their order. */
    public readonly Failed: string[] = [];

    /** The status that the font set of the document tells. */
    public FontStatus: FontFaceSetLoadStatus = "loaded";

    /** The call that applies an update, which StartRenderer returned. */
    public readonly Apply: (message: string) => void;

    /** Makes the page with the mount element and the splash, and starts the renderer in it. */
    public constructor() {
        this.Window = NewWindow();
        const document = this.Window.document;
        const fonts = new this.Window.EventTarget();
        Object.defineProperty(fonts, "status", { get: () => this.FontStatus });
        Object.defineProperty(document, "fonts", { value: fonts });
        Object.defineProperty(this.Window, "ResizeObserver", { value: IdleResizeObserver });
        this.Mount = document.createElement("div");
        this.Mount.id = "app";
        this.Mount.toggleAttribute("inert", true);
        this.Splash = document.createElement("div");
        this.Splash.className = "splash";
        document.body.append(this.Mount, this.Splash);
        this.Apply = StartRenderer(document, {
            Send: message => {
                this.Sent.push(message);
            },
            Fail: text => {
                this.Failed.push(text);
            },
        });
    }

    /** Whether the splash is closed and the mount element takes input. Throws when only one of the two holds. */
    public IsShown(): boolean {
        const isClosed = this.Splash.classList.contains(_splashCloseClass);
        Assert.equal(this.Mount.hasAttribute("inert"), !isClosed);
        return isClosed;
    }

    /** Settles after the page drew a few frames. */
    public async DrawFrames(): Promise<void> {
        await NextFrame(this.Window);
        await NextFrame(this.Window);
        await NextFrame(this.Window);
    }

    /** Presses the letter with Control, and returns whether the default action of the key press was canceled. */
    public PressControl(letter: string): boolean {
        const event = new this.Window.KeyboardEvent("keydown",
            { key: letter, code: `Key${letter.toUpperCase()}`, ctrlKey: true, bubbles: true, cancelable: true });
        return !this.Window.document.body.dispatchEvent(event);
    }

    /** The messages that the renderer sent, read as JSON, in their order. */
    public Reports(): readonly unknown[] {
        return this.Sent.map((message): unknown => JSON.parse(message));
    }
}

await test("StartRenderer draws an update, closes the splash and tells that the UI shows", async () => {
    const page = new StartedPage();
    let shown = 0;
    page.Window.document.addEventListener(UIShownEvent, () => {
        shown++;
    });
    await page.DrawFrames();
    Assert.equal(page.IsShown(), false);
    page.Apply(Update(1, _buttonWindow));
    Assert.ok(page.Mount.querySelector("[data-shape=Window] > button"));
    Assert.equal(page.IsShown(), false);
    await page.DrawFrames();
    Assert.equal(page.IsShown(), true);
    Assert.equal(shown, 1);
    Assert.deepEqual(page.Failed, []);
});

await test("the splash stays until the fonts are loaded", async () => {
    const page = new StartedPage();
    page.FontStatus = "loading";
    page.Apply(Update(1, _buttonWindow));
    await page.DrawFrames();
    Assert.equal(page.IsShown(), false);
    page.FontStatus = "loaded";
    await page.DrawFrames();
    Assert.equal(page.IsShown(), true);
});

await test("the splash stays until every picture is loaded", async () => {
    const page = new StartedPage();
    const picture = page.Window.document.createElement("img");
    let isComplete = false;
    Object.defineProperty(picture, "complete", { get: () => isComplete });
    page.Splash.append(picture);
    page.Apply(Update(1, _buttonWindow));
    await page.DrawFrames();
    Assert.equal(page.IsShown(), false);
    isComplete = true;
    await page.DrawFrames();
    Assert.equal(page.IsShown(), true);
});

await test("the splash stays until the tab strip has an entry at its place", async () => {
    const page = new StartedPage();
    page.Apply(Update(1, _busyStripWindow));
    await page.DrawFrames();
    Assert.equal(page.IsShown(), false);
    page.Apply(Update(2, _placedEntry));
    await page.DrawFrames();
    Assert.equal(page.IsShown(), true);
    Assert.deepEqual(page.Failed, []);
});

await test("an update that fails a check goes to the sink and leaves the splash open", async () => {
    const page = new StartedPage();
    page.Apply(Update(2, _buttonWindow));
    Assert.equal(page.Failed.length, 1);
    Assert.match(page.Failed[0] ?? "", /^InvalidMessageError: /);
    Assert.equal(page.Mount.childElementCount, 0);
    await page.DrawFrames();
    Assert.equal(page.IsShown(), false);
});

await test("an error of a script of the page goes to the sink of the bridge as its text and its stack", () => {
    const page = new StartedPage();
    const error = new Error("A script of the page failed");
    error.stack = "Run@app://localhost/host.js:1:2";
    page.Window.dispatchEvent(new page.Window.ErrorEvent("error", { error, message: error.message }));
    Assert.deepEqual(page.Failed, ["Error: A script of the page failed\nRun@app://localhost/host.js:1:2"]);
});

await test("the renderer sends the reports of the input and of the nodes through the bridge in one order", () => {
    const page = new StartedPage();
    page.Apply(Update(1, _buttonWindow));
    const button = page.Mount.querySelector("button");
    Assert.ok(button);
    button.dispatchEvent(new page.Window.MouseEvent("mousedown", { bubbles: true, button: PrimaryButton }));
    button.click();
    Assert.deepEqual(page.Reports(), Messages([
        { Kind: "PointerButtonPressed", PointerButton: "Left", DefaultCanceled: false },
        { Kind: "Clicked", Node: 2 },
    ]));
});

await test("a key pressed before a new input policy arrives gets the decision of the policy before", () => {
    const page = new StartedPage();
    Assert.equal(page.PressControl("t"), false);
    page.Apply(Update(1, [PolicyOf("LetterT")]));
    Assert.equal(page.PressControl("t"), true);
    page.Apply(Update(2, [PolicyOf("LetterW")]));
    Assert.equal(page.PressControl("t"), false);
    Assert.equal(page.PressControl("w"), true);
    Assert.deepEqual(page.Reports(), Messages([
        ControlPress("LetterT", false), ControlPress("LetterT", true), ControlPress("LetterT", false),
        ControlPress("LetterW", true),
    ]));
});

await test("a stale input policy is rejected and leaves the policy as it was", () => {
    const page = new StartedPage();
    const first = Update(1, [PolicyOf("LetterT")]);
    page.Apply(first);
    page.Apply(Update(2, [PolicyOf("LetterW")]));
    page.Apply(first);
    Assert.equal(page.Failed.length, 1);
    const error = page.Failed[0];
    Assert.ok(error instanceof InvalidMessageError);
    Assert.match(error.message, /is stale/);
    Assert.equal(page.PressControl("t"), false);
    Assert.equal(page.PressControl("w"), true);
});

await test("StartRenderer throws when the page holds no mount element", () => {
    const document = NewWindow().document;
    Assert.throws(() => StartRenderer(document, {
        Send: () => undefined,
        Fail: () => undefined,
    }), /#app/);
});