import Assert from "node:assert/strict";
import { test } from "node:test";
import { OpenTabs } from "../Tabs/TabRules.ts";
import { RepeatedTabChords, TabShortcuts } from "../Tabs/TabShortcuts.ts";
import { NewThreeTabs } from "../Tabs/TestTabs.ts";
import { ListenToShortcuts, type Shortcuts } from "./Shortcuts.ts";

/** The value of button of a mouse event for the back button. */
const _backButton = 3;

/** The value of button of a mouse event for the forward button. */
const _forwardButton = 4;

/** Makes a page that follows the shortcuts, of which the repeated chords act again while their keys are held. */
function PageWith(shortcuts: () => Shortcuts, repeatedChords: ReadonlySet<string> = new Set()): Document {
    const page = document.implementation.createHTMLDocument();
    ListenToShortcuts(page, shortcuts, repeatedChords);
    return page;
}

/**
 * Presses the key on the page and holds it until the press repeats once. Tells for the press and for its repeat whether
 * the browser would still do what it does on it.
 */
function Hold(page: Document, press: KeyboardEventInit): readonly boolean[] {
    return [false, true].map(repeat => page.body.dispatchEvent(
        new KeyboardEvent("keydown", { ...press, repeat, bubbles: true, cancelable: true })));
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

await test("a held key acts once and a repeated chord again, and the browser acts on neither", () => {
    const done: string[] = [];
    const chords = ["Control+KeyW", "Control+Tab"].map(chord => [chord, () => {
        done.push(chord);
    }] as const);
    const page = PageWith(() => new Map(chords), new Set(["Control+Tab"]));
    Assert.deepEqual(Hold(page, { key: "w", code: "KeyW", ctrlKey: true }), [false, false]);
    Assert.deepEqual(Hold(page, { key: "Tab", code: "Tab", ctrlKey: true }), [false, false]);
    Assert.deepEqual(done, ["Control+KeyW", "Control+Tab", "Control+Tab"]);
});

await test("a held key closes, brings back or adds one tab, with Command on a Mac", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    [false, true].forEach(isMac => {
        const tabs = NewThreeTabs();
        const page = PageWith(() => TabShortcuts(tabs, isMac, false), RepeatedTabChords);
        const modifier: KeyboardEventInit = isMac ? { metaKey: true } : { ctrlKey: true };
        const presses: readonly KeyboardEventInit[] =
            [{ code: "KeyW" }, { code: "KeyW" }, { code: "KeyT", shiftKey: true }, { code: "KeyT" }];
        const counts = presses.map(press => {
            Hold(page, { ...press, ...modifier });
            return OpenTabs(tabs.State.getState()).length;
        });
        Assert.deepEqual(counts, [2, 1, 2, 3]);
    });
});

await test("a held key goes on from tab to tab", () => {
    const tabs = NewThreeTabs();
    const page = PageWith(() => TabShortcuts(tabs, true, false), RepeatedTabChords);
    const presses: readonly KeyboardEventInit[] = [
        { code: "Tab", ctrlKey: true }, { code: "Tab", ctrlKey: true, shiftKey: true },
        { code: "BracketRight", metaKey: true, shiftKey: true }, { code: "BracketLeft", metaKey: true, shiftKey: true },
    ];
    const selected = presses.map(press => {
        Hold(page, press);
        return tabs.State.getState().SelectedId;
    });
    Assert.deepEqual(selected, [2, 3, 2, 3]);
});