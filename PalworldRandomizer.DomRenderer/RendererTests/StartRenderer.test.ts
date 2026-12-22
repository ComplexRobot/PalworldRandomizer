import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { StartRenderer } from "../Renderer/StartRenderer.ts";
import { InvalidMessageError } from "../Wire/InvalidMessageError.ts";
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

    /** The errors that the renderer handed the sink, in their order. */
    public readonly Failed: unknown[] = [];

    /** The call that applies an update, which StartRenderer returned. */
    public readonly Apply: (message: string) => void;

    /** Makes the page with the mount element and the splash, and starts the renderer in it. */
    public constructor() {
        this.Window = NewWindow();
        const document = this.Window.document;
        this.Mount = document.createElement("div");
        this.Mount.id = "app";
        this.Splash = document.createElement("div");
        this.Splash.className = "splash";
        document.body.append(this.Mount, this.Splash);
        this.Apply = StartRenderer(document, {
            Send: message => {
                this.Sent.push(message);
            },
            Fail: error => {
                this.Failed.push(error);
            },
        });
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

await test("StartRenderer draws an update into the mount element and closes the splash once it applied one", () => {
    const page = new StartedPage();
    Assert.equal(page.Splash.classList.contains(_splashCloseClass), false);
    page.Apply(Update(1, _buttonWindow));
    Assert.ok(page.Mount.querySelector("[data-shape=Window] > button"));
    Assert.equal(page.Splash.classList.contains(_splashCloseClass), true);
    Assert.deepEqual(page.Failed, []);
});

await test("an update that fails a check goes to the sink and leaves the mount and the splash as they were", () => {
    const page = new StartedPage();
    page.Apply(Update(2, _buttonWindow));
    Assert.equal(page.Failed.length, 1);
    Assert.ok(page.Failed[0] instanceof InvalidMessageError);
    Assert.equal(page.Mount.childElementCount, 0);
    Assert.equal(page.Splash.classList.contains(_splashCloseClass), false);
});

await test("an error of a script of the page goes to the sink of the bridge", () => {
    const page = new StartedPage();
    const error = new Error("A script of the page failed");
    page.Window.dispatchEvent(new page.Window.ErrorEvent("error", { error, message: error.message }));
    Assert.deepEqual(page.Failed, [error]);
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