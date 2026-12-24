import Assert from "node:assert/strict";
import { test } from "node:test";
import { ListenToShortcuts, type Shortcuts } from "./Shortcuts.ts";

/** The value of button of a mouse event for the back button. */
const _backButton = 3;

/** The value of button of a mouse event for the forward button. */
const _forwardButton = 4;

/** Makes a page that follows the shortcuts. */
function PageWith(shortcuts: () => Shortcuts): Document {
    const page = document.implementation.createHTMLDocument();
    ListenToShortcuts(page, shortcuts);
    return page;
}

/** Raises the event of the button on the page and tells whether the browser would still do what it does on it. */
function KeepsDefault(page: Document, type: "mousedown" | "mouseup", button: number): boolean {
    return page.body.dispatchEvent(new MouseEvent(type, { button, bubbles: true, cancelable: true }));
}

/** Inserts the text into the page, as a key or the list of emojis does, and tells whether the page takes it. */
function TakesText(page: Document, text: string): boolean {
    return page.body.dispatchEvent(
        new InputEvent("beforeinput", { inputType: "insertText", data: text, bubbles: true, cancelable: true }));
}

await test("a side button does once what its chord does, and its press and its release are canceled", () => {
    const done: string[] = [];
    const chords = ["MouseBack", "MouseForward"].map(chord => [chord, () => {
        done.push(chord);
    }] as const);
    const page = PageWith(() => new Map(chords));
    [_backButton, _forwardButton].forEach(button => {
        Assert.equal(KeepsDefault(page, "mousedown", button), false);
        Assert.equal(KeepsDefault(page, "mouseup", button), false);
    });
    Assert.deepEqual(done, ["MouseBack", "MouseForward"]);
});

await test("a button without a shortcut keeps what the browser does on its press and its release", () => {
    const page = PageWith(() => new Map([["MouseBack", () => undefined]]));
    [0, 1, 2, _forwardButton].forEach(button => {
        Assert.equal(KeepsDefault(page, "mousedown", button), true);
        Assert.equal(KeepsDefault(page, "mouseup", button), true);
    });
});

await test("the shortcuts are those at the time of the press, and a release follows its own press", () => {
    let shortcuts: Shortcuts = new Map();
    const page = PageWith(() => shortcuts);
    Assert.equal(KeepsDefault(page, "mousedown", _backButton), true);
    shortcuts = new Map([["MouseBack", () => {
        shortcuts = new Map();
    }]]);
    Assert.equal(KeepsDefault(page, "mouseup", _backButton), true);
    Assert.equal(KeepsDefault(page, "mousedown", _backButton), false);
    Assert.equal(KeepsDefault(page, "mouseup", _backButton), false);
    Assert.equal(KeepsDefault(page, "mousedown", _backButton), true);
    Assert.equal(KeepsDefault(page, "mouseup", _backButton), true);
});

await test("the character of a shortcut is dropped once, and an emoji or a phrase after a shortcut is not", () => {
    const page = PageWith(() => new Map([["Control+KeyT", () => undefined]]));
    const press: KeyboardEventInit = { key: "t", code: "KeyT", ctrlKey: true, bubbles: true, cancelable: true };
    Assert.equal(page.body.dispatchEvent(new KeyboardEvent("keydown", press)), false);
    Assert.equal(TakesText(page, "\u{1F600}"), true);
    Assert.equal(TakesText(page, "a dictated phrase"), true);
    Assert.equal(TakesText(page, "t"), false);
    Assert.equal(TakesText(page, "t"), true);
});