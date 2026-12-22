import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { InputCapture } from "../Renderer/InputCapture.ts";
import type { Report } from "../Wire/ReportWriter.ts";
import type { InputPolicy } from "../Wire/UpdateOperations.ts";
import { NewWindow } from "./NewWindow.ts";

/** The number that a mouse event gives the back side button. */
const _backButton = 3;

/** The number that a mouse event gives the forward side button. */
const _forwardButton = 4;

/** The numbers that a mouse event gives the primary, middle and secondary buttons, and a button past them all. */
const _otherButtons: readonly number[] = [0, 1, 2, 5];

/** The kind of input of the text that a key types. */
const _typedText = "insertText";

/** A key press as an input policy names it. */
type NamedKeyPress = InputPolicy["KeyPresses"][number];

/** The input policy that names the key presses and the pointer buttons, with presentation's rule for text. */
function PolicyOf(keyPresses: readonly NamedKeyPress[],
    pointerButtons: InputPolicy["PointerButtons"] = []): InputPolicy {
    return {
        Kind: "SetInputPolicy",
        KeyPresses: keyPresses,
        PointerButtons: pointerButtons,
        TextDroppingModifiers: ["Control", "Command"],
        TextKeepingModifiers: ["Alt"],
    };
}

/** A document with a focused text box and an input capture that follows a policy, with the reports that it sends. */
class CapturedPage {
    /** The window of the document. */
    public readonly Window: jsdom.DOMWindow;

    /** The text box that has the focus. */
    public readonly TextBox: HTMLInputElement;

    /** The capture. */
    public readonly Capture: InputCapture;

    /** The reports that the capture sent, in their order. */
    public readonly Reports: Report[] = [];

    /** Makes the document, the text box and the capture, which follows the policy. */
    public constructor(policy: InputPolicy = PolicyOf([])) {
        this.Window = NewWindow();
        const document = this.Window.document;
        this.TextBox = document.createElement("input");
        document.body.append(this.TextBox);
        this.TextBox.focus();
        this.Capture = new InputCapture(document, report => {
            this.Reports.push(report);
        });
        this.Capture.Follow(policy);
    }

    /** Presses a key on the text box, and returns whether the default action of the key press was canceled. */
    public Press(key: KeyboardEventInit): boolean {
        return Canceled(this.TextBox, new this.Window.KeyboardEvent("keydown", { ...Dispatched(), ...key }));
    }

    /** Types into the text box text of the kind of input, and returns whether the default action was canceled. */
    public Type(inputType: string): boolean {
        return Canceled(this.TextBox, new this.Window.InputEvent("beforeinput", { inputType, ...Dispatched() }));
    }

    /** Raises the mouse event on the body with the button, and returns whether its default action was canceled. */
    public Mouse(type: "mousedown" | "mouseup", button: number): boolean {
        return Canceled(this.Window.document.body, new this.Window.MouseEvent(type, { button, ...Dispatched() }));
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

/** The report of a press of the key with the modifier keys, whose default action stayed unless told otherwise. */
function KeyPressed(key: string, modifiers: readonly string[] = [], defaultCanceled = false): unknown {
    return { Kind: "KeyPressed", Key: key, Modifiers: modifiers, DefaultCanceled: defaultCanceled };
}

/** The report of the text that a key types. */
function TextInput(defaultCanceled: boolean): unknown {
    return { Kind: "TextInput", DefaultCanceled: defaultCanceled };
}

/** The report of a press of the pointer button, whose default action stayed unless told otherwise. */
function PointerButtonPressed(button: string, defaultCanceled = false): unknown {
    return { Kind: "PointerButtonPressed", PointerButton: button, DefaultCanceled: defaultCanceled };
}

/** The reports that pressing each key sends, one each, on a fresh page whose policy names no key. */
function KeyReports(keys: readonly KeyboardEventInit[]): readonly unknown[] {
    const page = new CapturedPage();
    keys.forEach(key => {
        page.Press(key);
    });
    return page.Reports;
}

/** Whether the default action of each key press is canceled, on a fresh page with the policy. */
function CanceledPresses(policy: InputPolicy, keys: readonly KeyboardEventInit[]): readonly boolean[] {
    const page = new CapturedPage(policy);
    return keys.map(key => page.Press(key));
}

await test("the Meta key goes as Command and the Control key as Control, with the modifiers in wire order", () => {
    Assert.deepEqual(KeyReports([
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
    Assert.deepEqual(KeyReports(presses), digits.map(digit => KeyPressed(`Digit${digit}`, ["Command"])));
    Assert.deepEqual(KeyReports([
        { key: "&", code: "Digit1", ctrlKey: true },
        { key: "1", code: "Numpad1", ctrlKey: true },
    ]), [KeyPressed("Digit1", ["Control"]), KeyPressed("Other", ["Control"])]);
});

await test("the tab cycling keys go as Tab and the bracket keys with their modifiers", () => {
    Assert.deepEqual(KeyReports([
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
    Assert.deepEqual(KeyReports([
        { key: "T", code: "KeyT", ctrlKey: true, shiftKey: true },
        { key: "T", code: "KeyT", metaKey: true, shiftKey: true },
    ]), [KeyPressed("LetterT", ["Control", "Shift"]), KeyPressed("LetterT", ["Shift", "Command"])]);
});

await test("the back and forward keys go as Alt with an arrow, Command with a bracket and the browser keys", () => {
    Assert.deepEqual(KeyReports([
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
    Assert.deepEqual(KeyReports([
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
    Assert.deepEqual(KeyReports([
        { key: "Control", code: "ControlLeft", ctrlKey: true },
        { key: "Meta", code: "MetaLeft", metaKey: true },
        { key: "a", code: "KeyA" },
        { key: "Enter", code: "Enter" },
    ]), [KeyPressed("Other", ["Control"]), KeyPressed("Other", ["Command"]), KeyPressed("Other"), KeyPressed("Other")]);
});

await test("a policy with Command keys cancels them and keeps the Control keys, and the other way round", () => {
    const presses: readonly KeyboardEventInit[] = [
        { key: "t", code: "KeyT", metaKey: true },
        { key: "t", code: "KeyT", ctrlKey: true },
        { key: "T", code: "KeyT", metaKey: true, shiftKey: true },
        { key: "1", code: "Digit1", metaKey: true },
        { key: "1", code: "Digit1", ctrlKey: true },
        { key: "t", code: "KeyT" },
    ];
    const keys = (modifier: "Command" | "Control"): InputPolicy => PolicyOf([
        { Key: "LetterT", Modifiers: [modifier] }, { Key: "Digit1", Modifiers: [modifier] },
    ]);
    Assert.deepEqual(CanceledPresses(keys("Command"), presses), [true, false, false, true, false, false]);
    Assert.deepEqual(CanceledPresses(keys("Control"), presses), [false, true, false, false, true, false]);
});

await test("the keys that restore, cycle and go back are canceled with exactly their modifiers in any order", () => {
    const policy = PolicyOf([
        { Key: "LetterT", Modifiers: ["Shift", "Control"] }, { Key: "Tab", Modifiers: ["Control"] },
        { Key: "CloseBracket", Modifiers: ["Command", "Shift"] }, { Key: "Left", Modifiers: ["Alt"] },
        { Key: "BrowserForward", Modifiers: [] },
    ]);
    Assert.deepEqual(CanceledPresses(policy, [
        { key: "T", code: "KeyT", ctrlKey: true, shiftKey: true },
        { key: "Tab", code: "Tab", ctrlKey: true },
        { key: "}", code: "BracketRight", shiftKey: true, metaKey: true },
        { key: "ArrowLeft", code: "ArrowLeft", altKey: true },
        { key: "BrowserForward", code: "BrowserForward" },
    ]), [true, true, true, true, true]);
    Assert.deepEqual(CanceledPresses(policy, [
        { key: "t", code: "KeyT", ctrlKey: true },
        { key: "Tab", code: "Tab", ctrlKey: true, shiftKey: true },
        { key: "]", code: "BracketRight", metaKey: true },
        { key: "ArrowRight", code: "ArrowRight", altKey: true },
        { key: "BrowserForward", code: "BrowserForward", altKey: true },
    ]), [false, false, false, false, false]);
});

await test("a key press whose default action cannot be canceled is reported as not canceled", () => {
    const page = new CapturedPage(PolicyOf([{ Key: "Tab", Modifiers: ["Control"] }]));
    page.Press({ key: "Tab", code: "Tab", ctrlKey: true, cancelable: false });
    Assert.deepEqual(page.Reports, [KeyPressed("Tab", ["Control"])]);
});

await test("text typed with Control or Command held is canceled unless Alt is held too", () => {
    const page = new CapturedPage();
    const presses: readonly KeyboardEventInit[] = [
        { key: "e", code: "KeyE", ctrlKey: true },
        { key: "e", code: "KeyE", metaKey: true },
        { key: "\u20ac", code: "KeyE", ctrlKey: true, altKey: true },
        { key: "\u00e9", code: "KeyE", metaKey: true, altKey: true },
        { key: "e", code: "KeyE", altKey: true },
        { key: "E", code: "KeyE", shiftKey: true },
        { key: "e", code: "KeyE" },
    ];
    const typed = presses.map(key => [page.Press(key), page.Type(_typedText)]);
    Assert.deepEqual(typed, [
        [false, true], [false, true], [false, false], [false, false], [false, false], [false, false], [false, false],
    ]);
    Assert.deepEqual(page.Reports.slice(0, 2), [KeyPressed("Other", ["Control"]), TextInput(true)]);
    Assert.deepEqual(page.Reports.slice(-2), [KeyPressed("Other"), TextInput(false)]);
});

await test("the text after a canceled key is canceled once, also after a new policy and with Alt held", () => {
    const page = new CapturedPage(PolicyOf([{ Key: "Left", Modifiers: ["Alt"] }]));
    Assert.equal(page.Press({ key: "ArrowLeft", code: "ArrowLeft", altKey: true }), true);
    page.Capture.Follow(PolicyOf([]));
    Assert.equal(page.Type(_typedText), true);
    Assert.equal(page.Type(_typedText), false);
    Assert.deepEqual(page.Reports, [KeyPressed("Left", ["Alt"], true), TextInput(true), TextInput(false)]);
});

await test("keys and text of an input method that composes, and text that no key types, send no report", () => {
    const page = new CapturedPage(PolicyOf([{ Key: "Escape", Modifiers: [] }]));
    Assert.equal(page.Press({ key: "Escape", code: "Escape", isComposing: true }), false);
    Assert.equal(page.Type("insertCompositionText"), false);
    Assert.equal(page.Type("insertFromPaste"), false);
    Assert.deepEqual(page.Reports, []);
});

await test("the side buttons go as Back and Forward, and a release is canceled only after a canceled press", () => {
    const page = new CapturedPage(PolicyOf([], ["Back"]));
    Assert.equal(page.Mouse("mousedown", _backButton), true);
    page.Capture.Follow(PolicyOf([]));
    Assert.equal(page.Mouse("mouseup", _backButton), true);
    Assert.equal(page.Mouse("mousedown", _forwardButton), false);
    Assert.equal(page.Mouse("mouseup", _forwardButton), false);
    Assert.equal(page.Mouse("mousedown", _backButton), false);
    Assert.equal(page.Mouse("mouseup", _backButton), false);
    Assert.deepEqual(page.Reports,
        [PointerButtonPressed("Back", true), PointerButtonPressed("Forward"), PointerButtonPressed("Back")]);
});

await test("each pointer button with a name goes by its name, and a button without one sends no report", () => {
    const page = new CapturedPage();
    _otherButtons.forEach(button => {
        page.Mouse("mousedown", button);
    });
    Assert.deepEqual(page.Reports,
        [PointerButtonPressed("Left"), PointerButtonPressed("Middle"), PointerButtonPressed("Right")]);
});

await test("a canceled default is canceled before the listeners of the target run, and a kept one stays", () => {
    const page = new CapturedPage(PolicyOf([{ Key: "LetterW", Modifiers: ["Control"] }], ["Back"]));
    /** Whether the default action of each event was canceled when it reached the text box or the body. */
    const seen: boolean[] = [];
    [page.TextBox, page.Window.document.body].forEach(target => {
        ["keydown", "beforeinput", "mousedown"].forEach(type => {
            target.addEventListener(type, event => {
                seen.push(event.defaultPrevented);
            });
        });
    });
    const canceled = [
        page.Press({ key: "w", code: "KeyW", ctrlKey: true }), page.Type(_typedText),
        page.Press({ key: "w", code: "KeyW" }), page.Type(_typedText),
        page.Mouse("mousedown", _backButton), page.Mouse("mousedown", _forwardButton),
    ];
    Assert.deepEqual(canceled, [true, true, false, false, true, false]);
    // A key press and a typed text reach the text box and then the body, and a press reaches only the body.
    Assert.deepEqual(seen, [true, true, true, true, false, false, false, false, true, false]);
});