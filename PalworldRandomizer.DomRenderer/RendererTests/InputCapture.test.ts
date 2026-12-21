import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { InputCapture } from "../Renderer/InputCapture.ts";
import { WireVersion } from "../Wire/WireProtocol.ts";
import { NewWindow } from "./NewWindow.ts";

/** The number that a mouse event gives the back side button. */
const _backButton = 3;

/** The number that a mouse event gives the forward side button. */
const _forwardButton = 4;

/** The numbers that a mouse event gives the primary, middle and secondary buttons, and a button past them all. */
const _otherButtons: readonly number[] = [0, 1, 2, 5];

/** The kind of input of the text that a key types. */
const _typedText = "insertText";

/**
 * A document with a focused text box and an input capture, whose stand-in for presentation keeps each query and
 * answers with the decisions that the test gives, in order, and then keeps every default action.
 */
class CapturedPage {
    /** The window of the document. */
    public readonly Window: jsdom.DOMWindow;

    /** The text box that has the focus. */
    public readonly TextBox: HTMLInputElement;

    /** The queries that the capture sent, read as JSON, in their order. */
    public readonly Queries: unknown[] = [];

    /** The decisions of the stand-in that are left, whether to cancel the default action of each next query. */
    private readonly _decisions: boolean[];

    /** Makes the document, the text box and the capture, whose stand-in answers with the decisions in order. */
    public constructor(decisions: readonly boolean[] = []) {
        this._decisions = [...decisions];
        this.Window = NewWindow();
        const document = this.Window.document;
        this.TextBox = document.createElement("input");
        document.body.append(this.TextBox);
        this.TextBox.focus();
        new InputCapture(document, message => this.Ask(message));
    }

    /** Presses a key on the text box, and returns whether the default action of the key press was canceled. */
    public Press(key: KeyboardEventInit): boolean {
        return Canceled(this.TextBox, new this.Window.KeyboardEvent("keydown", { ...key, ...Dispatched() }));
    }

    /** Types into the text box text of the kind of input, and returns whether the default action was canceled. */
    public Type(inputType: string): boolean {
        return Canceled(this.TextBox, new this.Window.InputEvent("beforeinput", { inputType, ...Dispatched() }));
    }

    /** Raises the mouse event on the body with the button, and returns whether its default action was canceled. */
    public Mouse(type: "mousedown" | "mouseup", button: number): boolean {
        return Canceled(this.Window.document.body, new this.Window.MouseEvent(type, { button, ...Dispatched() }));
    }

    /** Keeps the query of the query message, and returns the decision message of the next decision. */
    private Ask(message: string): string {
        const parsed = JSON.parse(message) as Record<string, unknown>;
        Assert.equal(parsed.Kind, "Query");
        Assert.equal(parsed.Version, WireVersion);
        this.Queries.push(parsed.Query);
        const cancelsDefault = this._decisions.shift() ?? false;
        return JSON.stringify({ Kind: "Decision", Version: WireVersion, CancelsDefault: cancelsDefault });
    }
}

/** The fields of an event that bubbles and whose default action can be canceled, as the browser raises it. */
function Dispatched(): EventInit {
    return { bubbles: true, cancelable: true };
}

/** Raises the event on the target, and returns whether its default action was canceled. */
function Canceled(target: EventTarget, event: Event): boolean {
    return !target.dispatchEvent(event);
}

/** The query about a press of the key with the modifier keys. */
function KeyPressed(key: string, modifiers: readonly string[] = []): unknown {
    return { Kind: "KeyPressed", Key: key, Modifiers: modifiers };
}

/** The query about the text that a key types. */
const _textInput = { Kind: "TextInput" } as const;

/** The query about a press of the pointer button. */
function PointerButtonPressed(button: string): unknown {
    return { Kind: "PointerButtonPressed", PointerButton: button };
}

/** The queries that pressing each key sends, one each, on a fresh page. */
function KeyQueries(keys: readonly KeyboardEventInit[]): readonly unknown[] {
    const page = new CapturedPage();
    keys.forEach(key => {
        page.Press(key);
    });
    return page.Queries;
}

await test("the Meta key goes as Command and the Control key as Control, with the modifiers in wire order", () => {
    Assert.deepEqual(KeyQueries([
        { key: "t", code: "KeyT", metaKey: true },
        { key: "t", code: "KeyT", ctrlKey: true },
        { key: "w", code: "KeyW", metaKey: true, ctrlKey: true, altKey: true, shiftKey: true },
    ]), [
        KeyPressed("LetterT", ["Command"]),
        KeyPressed("LetterT", ["Control"]),
        KeyPressed("LetterW", ["Control", "Shift", "Alt", "Command"]),
    ]);
});

await test("a digit goes by its place in the top row, whatever the layout types there", () => {
    const digits = ["1", "2", "3", "4", "5", "6", "7", "8", "9"];
    const presses = digits.map((digit): KeyboardEventInit => ({ key: digit, code: `Digit${digit}`, metaKey: true }));
    Assert.deepEqual(KeyQueries(presses), digits.map(digit => KeyPressed(`Digit${digit}`, ["Command"])));
    Assert.deepEqual(KeyQueries([
        { key: "&", code: "Digit1", ctrlKey: true },
        { key: "1", code: "Numpad1", ctrlKey: true },
    ]), [KeyPressed("Digit1", ["Control"]), KeyPressed("Other", ["Control"])]);
});

await test("the tab cycling keys go as Tab and the bracket keys with their modifiers", () => {
    Assert.deepEqual(KeyQueries([
        { key: "Tab", code: "Tab", ctrlKey: true },
        { key: "Tab", code: "Tab", ctrlKey: true, shiftKey: true },
        { key: "}", code: "BracketRight", shiftKey: true, metaKey: true },
        { key: "{", code: "BracketLeft", shiftKey: true, metaKey: true },
    ]), [
        KeyPressed("Tab", ["Control"]),
        KeyPressed("Tab", ["Control", "Shift"]),
        KeyPressed("CloseBracket", ["Shift", "Command"]),
        KeyPressed("OpenBracket", ["Shift", "Command"]),
    ]);
});

await test("restoring a tab goes as the letter T with Shift, whose value is a capital", () => {
    Assert.deepEqual(KeyQueries([
        { key: "T", code: "KeyT", ctrlKey: true, shiftKey: true },
        { key: "T", code: "KeyT", metaKey: true, shiftKey: true },
    ]), [KeyPressed("LetterT", ["Control", "Shift"]), KeyPressed("LetterT", ["Shift", "Command"])]);
});

await test("the back and forward keys go as Alt with an arrow, Command with a bracket and the browser keys", () => {
    Assert.deepEqual(KeyQueries([
        { key: "ArrowLeft", code: "ArrowLeft", altKey: true },
        { key: "ArrowRight", code: "ArrowRight", altKey: true },
        { key: "[", code: "BracketLeft", metaKey: true },
        { key: "]", code: "BracketRight", metaKey: true },
        { key: "BrowserBack", code: "BrowserBack" },
        { key: "BrowserForward", code: "BrowserForward" },
    ]), [
        KeyPressed("Left", ["Alt"]),
        KeyPressed("Right", ["Alt"]),
        KeyPressed("OpenBracket", ["Command"]),
        KeyPressed("CloseBracket", ["Command"]),
        KeyPressed("BrowserBack"),
        KeyPressed("BrowserForward"),
    ]);
});

await test("a letter follows the layout, and a key that types no Latin letter goes by its place", () => {
    Assert.deepEqual(KeyQueries([
        { key: "t", code: "KeyK", ctrlKey: true },
        { key: "z", code: "KeyW", ctrlKey: true },
        { key: "\u0435", code: "KeyT", ctrlKey: true },
        { key: "\u2020", code: "KeyT", altKey: true },
    ]), [
        KeyPressed("LetterT", ["Control"]),
        KeyPressed("Other", ["Control"]),
        KeyPressed("LetterT", ["Control"]),
        KeyPressed("LetterT", ["Alt"]),
    ]);
});

await test("a modifier key pressed alone and every key without a name go as Other", () => {
    Assert.deepEqual(KeyQueries([
        { key: "Control", code: "ControlLeft", ctrlKey: true },
        { key: "Meta", code: "MetaLeft", metaKey: true },
        { key: "a", code: "KeyA" },
        { key: "Enter", code: "Enter" },
    ]), [KeyPressed("Other", ["Control"]), KeyPressed("Other", ["Command"]), KeyPressed("Other"), KeyPressed("Other")]);
});

await test("text typed with Control and Alt held stays when kept, and text after Control alone is canceled", () => {
    const page = new CapturedPage([false, false, false, true]);
    Assert.equal(page.Press({ key: "\u20ac", code: "KeyE", ctrlKey: true, altKey: true }), false);
    Assert.equal(page.Type(_typedText), false);
    Assert.equal(page.Press({ key: "e", code: "KeyE", ctrlKey: true }), false);
    Assert.equal(page.Type(_typedText), true);
    Assert.deepEqual(page.Queries,
        [KeyPressed("Other", ["Control", "Alt"]), _textInput, KeyPressed("Other", ["Control"]), _textInput]);
});

await test("keys and text of an input method that composes, and text that no key types, send no query", () => {
    const page = new CapturedPage([true, true, true]);
    Assert.equal(page.Press({ key: "Escape", code: "Escape", isComposing: true }), false);
    Assert.equal(page.Type("insertCompositionText"), false);
    Assert.equal(page.Type("insertFromPaste"), false);
    Assert.deepEqual(page.Queries, []);
});

await test("the side buttons go as Back and Forward, and a release is canceled only after a canceled press", () => {
    const page = new CapturedPage([true, false, false]);
    Assert.equal(page.Mouse("mousedown", _backButton), true);
    Assert.equal(page.Mouse("mouseup", _backButton), true);
    Assert.equal(page.Mouse("mousedown", _forwardButton), false);
    Assert.equal(page.Mouse("mouseup", _forwardButton), false);
    Assert.equal(page.Mouse("mousedown", _backButton), false);
    Assert.equal(page.Mouse("mouseup", _backButton), false);
    Assert.deepEqual(page.Queries,
        [PointerButtonPressed("Back"), PointerButtonPressed("Forward"), PointerButtonPressed("Back")]);
});

await test("each pointer button with a name goes by its name, and a button without one sends no query", () => {
    const page = new CapturedPage();
    _otherButtons.forEach(button => {
        page.Mouse("mousedown", button);
    });
    Assert.deepEqual(page.Queries,
        [PointerButtonPressed("Left"), PointerButtonPressed("Middle"), PointerButtonPressed("Right")]);
});

await test("a canceled default is canceled before the listeners of the target run, and a kept one stays", () => {
    const page = new CapturedPage([true, false, true, false, true, false]);
    /** Whether the default action of each event was canceled when it reached the text box or the body. */
    const seen: boolean[] = [];
    [page.TextBox, page.Window.document.body].forEach(target => {
        ["keydown", "beforeinput", "mousedown"].forEach(type => {
            target.addEventListener(type, event => {
                seen.push(event.defaultPrevented);
            });
        });
    });
    const key: KeyboardEventInit = { key: "w", code: "KeyW", ctrlKey: true };
    const canceled = [
        page.Press(key), page.Press(key), page.Type(_typedText), page.Type(_typedText),
        page.Mouse("mousedown", _backButton), page.Mouse("mousedown", _backButton),
    ];
    Assert.deepEqual(canceled, [true, false, true, false, true, false]);
    // A key press and a typed text reach the text box and then the body, and a press reaches only the body.
    Assert.deepEqual(seen, [true, true, false, false, true, true, false, false, true, false]);
});