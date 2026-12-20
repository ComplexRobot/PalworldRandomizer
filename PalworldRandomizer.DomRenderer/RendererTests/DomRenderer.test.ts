import Assert from "node:assert/strict";
import { createRequire } from "node:module";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { CoreAppliers } from "../Renderer/CoreAppliers.ts";
import { DomRenderer } from "../Renderer/DomRenderer.ts";
import type { OperationAppliers } from "../Renderer/OperationAppliers.ts";
import { InvalidMessageError } from "../Wire/InvalidMessageError.ts";

/**
 * Makes the window of a fresh document with jsdom, which the require of Node.js loads. jiti, which loads the tests,
 * would evaluate the CommonJS files of jsdom itself and break the circular requires among them.
 */
function NewWindow(): jsdom.DOMWindow {
    const jsdomModule = createRequire(import.meta.url)("jsdom") as typeof jsdom;
    return new jsdomModule.JSDOM("<!DOCTYPE html>").window;
}

/** The pointer button that a plain press uses, the primary one. */
const _primaryButton = 0;

/** The pointer button that asks for a context menu, the secondary one. */
const _secondaryButton = 2;

/** The count of clicks of a click event that a press of the pointer started. */
const _pointerClickDetail = 1;

/** The count of clicks of a click event that the keyboard started. */
const _keyboardClickDetail = 0;

/** Fails the test that sends an operation that a later change draws. */
function Undrawn(): never {
    throw new Error("A test sent an operation that the renderer core does not draw");
}

/** The appliers of the renderer core, with each operation that a later change draws failing the test. */
const _appliers: OperationAppliers = {
    ...CoreAppliers,
    MakeSymbol: Undrawn,
    MakePicture: Undrawn,
    MakePopUpList: Undrawn,
    MakeListRow: Undrawn,
    MakePopUp: Undrawn,
    MakeTextBox: Undrawn,
    SetRows: Undrawn,
    SetCharacter: Undrawn,
    SetPicture: Undrawn,
    SetBoxText: Undrawn,
    SetPlaceholder: Undrawn,
    SetOpen: Undrawn,
    SetPlaces: Undrawn,
    CapturePointer: Undrawn,
};

/** The text of an update message with the sequence and the operations. */
function Update(sequence: number, operations: readonly unknown[]): string {
    return JSON.stringify({ Kind: "Update", Version: 1, Sequence: sequence, Operations: operations });
}

/** A child of a container, which takes the free space of the container when it fills. */
function Child(node: number, fills: boolean): { readonly Node: number; readonly Fills: boolean } {
    return { Node: node, Fills: fills };
}

/** The text contents of the children of the element, in their order. */
function ChildTexts(element: Element): readonly (string | null)[] {
    return Array.from(element.children).map(child => child.textContent);
}

/** A renderer that draws into the body of a fresh document, with the report messages that it sends. */
class Page {
    /** The window of the document. */
    public readonly Window: jsdom.DOMWindow;

    /** The body of the document, which holds the windows of the renderer. */
    public readonly Body: HTMLElement;

    /** The report messages that the renderer sent, in their order. */
    public readonly Sent: string[] = [];

    /** The renderer. */
    public readonly Renderer: DomRenderer;

    /** The sequence of the last update that the renderer applied. */
    private _sequence = 0;

    /** Makes the document and the renderer, and applies the first update with the operations. */
    public constructor(operations: readonly unknown[]) {
        this.Window = NewWindow();
        this.Body = this.Window.document.body;
        this.Renderer = new DomRenderer(this.Body, _appliers, message => {
            this.Sent.push(message);
        });
        this.Apply(operations);
    }

    /** Applies the next update with the operations. */
    public Apply(operations: readonly unknown[]): void {
        this.Renderer.Apply(Update(this._sequence + 1, operations));
        this._sequence++;
    }

    /** The first element in the body that the selector finds, which must exist. */
    public Find(selector: string): Element {
        const element = this.Body.querySelector(selector);
        Assert.ok(element, `${selector} finds no element`);
        return element;
    }

    /** The first button in the body, which must exist. */
    public Button(): HTMLButtonElement {
        const button = this.Body.querySelector("button");
        Assert.ok(button, "The body holds no button");
        return button;
    }

    /** The messages that the renderer sent, read as JSON, in their order. */
    public Reports(): readonly unknown[] {
        return this.Sent.map((message): unknown => JSON.parse(message));
    }

    /** An observer that records each change of the elements, attributes and texts in the body from now on. */
    public Observe(): MutationObserver {
        const observer = new this.Window.MutationObserver(() => undefined);
        observer.observe(this.Body, { subtree: true, childList: true, attributes: true, characterData: true });
        return observer;
    }
}

/**
 * A window that shows the tab strip 8, whose entries are 5 and 6 with the texts 3 and 4 and whose selected entry is 5.
 * The text 1 leads the strip, the text 2 trails it and the text 7 is made for a third entry and not shown.
 */
const _stripWindow = [
    { Kind: "MakeText", Node: 1, Role: "Plain" },
    { Kind: "MakeText", Node: 2, Role: "Plain" },
    { Kind: "MakeText", Node: 3, Role: "Plain" },
    { Kind: "MakeText", Node: 4, Role: "Plain" },
    { Kind: "MakeStripEntry", Node: 5, Content: 3 },
    { Kind: "MakeStripEntry", Node: 6, Content: 4 },
    { Kind: "MakeText", Node: 7, Role: "Plain" },
    { Kind: "MakeStrip", Node: 8, Leading: 1, Trailing: 2 },
    { Kind: "SetEntries", Node: 8, Entries: [5, 6] },
    { Kind: "SetSelected", Node: 5, Selected: true },
    { Kind: "MakeWindow", Node: 9, Content: 8 },
] as const;

/** A window that shows the container 4, whose children are the texts 1 and 2, and the text 3 that it does not show. */
const _containerWindow = [
    { Kind: "MakeText", Node: 1, Role: "Plain" },
    { Kind: "SetText", Node: 1, Text: "first" },
    { Kind: "MakeText", Node: 2, Role: "Heading" },
    { Kind: "SetText", Node: 2, Text: "second" },
    { Kind: "MakeText", Node: 3, Role: "Paragraph" },
    { Kind: "SetText", Node: 3, Text: "third" },
    { Kind: "MakeContainer", Node: 4, Role: "PageColumn", Direction: "Vertical", Scrolls: true },
    { Kind: "SetChildren", Node: 4, Children: [Child(1, false), Child(2, false)] },
    { Kind: "MakeWindow", Node: 5, Content: 4 },
] as const;

/** A window that shows the toolbar 4, whose children are the button 2, which shows the text 1, and the caption 3. */
const _buttonWindow = [
    { Kind: "MakeText", Node: 1, Role: "Plain" },
    { Kind: "SetText", Node: 1, Text: "Close" },
    { Kind: "MakeButton", Node: 2, Role: "FlatButton", Content: 1, ActivatesOnPress: false },
    { Kind: "MakeText", Node: 3, Role: "Caption" },
    { Kind: "SetText", Node: 3, Text: "before" },
    { Kind: "MakeContainer", Node: 4, Role: "Toolbar", Direction: "Horizontal", Scrolls: false },
    { Kind: "SetChildren", Node: 4, Children: [Child(2, false), Child(3, true)] },
    { Kind: "MakeWindow", Node: 5, Content: 4 },
] as const;

/** The selector of the caption of the button window. */
const _captionSelector = "[data-role=Caption]";

/** The report of a click of the button 2. */
const _clickedButton = { Kind: "Clicked", Node: 2 } as const;

await test("SetEntries that adds one entry to a tab strip makes one new element and keeps its siblings", () => {
    const page = new Page(_stripWindow);
    const list = page.Find("ul");
    const siblings = Array.from(list.children);
    const elementCount = page.Body.querySelectorAll("*").length;
    const observer = page.Observe();
    page.Apply([
        { Kind: "MakeStripEntry", Node: 10, Content: 7 },
        { Kind: "SetEntries", Node: 8, Entries: [5, 6, 10] },
    ]);
    const records = observer.takeRecords();
    const added = records.flatMap(record => Array.from(record.addedNodes));
    const removed = records.flatMap(record => Array.from(record.removedNodes));
    // The new entry 10 brings into the document the text 7, which the first update made.
    Assert.equal(page.Body.querySelectorAll("*").length, elementCount + 2);
    Assert.equal(removed.length, 0);
    Assert.equal(added.length, 1);
    Assert.equal(added[0], list.children.item(2));
    Assert.equal(list.children.length, 3);
    siblings.forEach((sibling, index) => {
        Assert.equal(list.children.item(index), sibling);
    });
});

await test("SetSelected marks the entry of the selected tab as the current item and takes the mark off", () => {
    const page = new Page(_stripWindow);
    const list = page.Find("ul");
    /** The mark of each entry as the current item, in the order of the entries. */
    const current = () => Array.from(list.children).map(entry => entry.getAttribute("aria-current"));
    Assert.deepEqual(current(), ["true", null]);
    page.Apply([{ Kind: "SetSelected", Node: 5, Selected: false }, { Kind: "SetSelected", Node: 6, Selected: true }]);
    Assert.deepEqual(current(), [null, "true"]);
});

await test("SetChildren puts the children in order in place of the children before and keeps each element", () => {
    const page = new Page(_containerWindow);
    const container = page.Find("[data-shape=Container]");
    const first = container.children.item(0);
    const second = container.children.item(1);
    Assert.equal(second?.localName, "h2");
    page.Apply([{ Kind: "SetChildren", Node: 4, Children: [Child(2, false), Child(3, true), Child(1, false)] }]);
    Assert.deepEqual(ChildTexts(container), ["second", "third", "first"]);
    Assert.equal(container.children.item(0), second);
    Assert.equal(container.children.item(2), first);
    Assert.deepEqual(Array.from(container.children).map(child => child.hasAttribute("data-fills")),
        [false, true, false]);
    page.Apply([{ Kind: "SetChildren", Node: 4, Children: [Child(3, false)] }]);
    Assert.deepEqual(ChildTexts(container), ["third"]);
    Assert.equal(first?.isConnected, false);
    page.Apply([{ Kind: "SetChildren", Node: 4, Children: [Child(1, false), Child(3, false)] }]);
    Assert.deepEqual(ChildTexts(container), ["first", "third"]);
    Assert.equal(container.children.item(0), first);
});

await test("Discard takes the elements of the nodes out of the document and their listeners off them", () => {
    const page = new Page(_buttonWindow);
    const button = page.Button();
    const caption = page.Find(_captionSelector);
    page.Apply([{ Kind: "Discard", Nodes: [2, 1] }]);
    Assert.equal(button.isConnected, false);
    Assert.equal(button.childElementCount, 0);
    Assert.equal(page.Find("[data-shape=Container]").firstElementChild, caption);
    button.click();
    Assert.deepEqual(page.Reports(), []);
    Assert.throws(() => {
        page.Apply([{ Kind: "Focus", Node: 2 }]);
    }, InvalidMessageError);
});

await test("Focus moves the keyboard focus to the element of the node, and an unrelated update leaves it there", () => {
    const page = new Page(_buttonWindow);
    const button = page.Button();
    page.Apply([{ Kind: "Focus", Node: 2 }]);
    Assert.equal(page.Window.document.activeElement, button);
    page.Apply([{ Kind: "SetText", Node: 3, Text: "after" }, { Kind: "SetShown", Node: 3, Shown: false }]);
    Assert.equal(page.Window.document.activeElement, button);
});

/** Second updates that the renderer rejects after the first update of the button window, each by its fault. */
const _rejectedUpdates: Readonly<Record<string, string>> = {
    "a stale update": Update(1, [{ Kind: "SetText", Node: 3, Text: "stale" }]),
    "an update that skips one": Update(3, [{ Kind: "SetText", Node: 3, Text: "skipped" }]),
    "a valid operation before an invalid one": Update(2, [
        { Kind: "SetText", Node: 3, Text: "valid" },
        { Kind: "SetText", Node: 2, Text: "a button is no text" },
    ]),
    "an operation on a node that was never made": Update(2, [{ Kind: "Focus", Node: 9 }]),
};

await test("a rejected update leaves the DOM unchanged, and the next update in order is applied", async context => {
    await Promise.all(Object.entries(_rejectedUpdates).map(([fault, message]) => context.test(fault, () => {
        const page = new Page(_buttonWindow);
        const markup = page.Body.innerHTML;
        const observer = page.Observe();
        Assert.throws(() => {
            page.Renderer.Apply(message);
        }, InvalidMessageError);
        Assert.equal(observer.takeRecords().length, 0);
        Assert.equal(page.Body.innerHTML, markup);
        page.Apply([{ Kind: "SetText", Node: 3, Text: "after" }]);
        Assert.equal(page.Find(_captionSelector).textContent, "after");
    })));
});

await test("a click on a button sends exactly one Clicked report", () => {
    const page = new Page(_buttonWindow);
    const button = page.Button();
    Assert.equal(button.type, "button");
    Assert.equal(button.textContent, "Close");
    button.click();
    Assert.deepEqual(page.Reports(), [{ Kind: "Report", Version: 1, Sequence: 1, Report: _clickedButton }]);
});

await test("a button that is clicked on a press reports a press of the primary button and a click by keyboard", () => {
    const page = new Page([
        { Kind: "MakeText", Node: 1, Role: "Plain" },
        { Kind: "MakeButton", Node: 2, Role: "SmallFlatButton", Content: 1, ActivatesOnPress: true },
        { Kind: "MakeWindow", Node: 3, Content: 2 },
    ]);
    const button = page.Button();
    const events = [
        new page.Window.MouseEvent("pointerdown", { button: _secondaryButton }),
        new page.Window.MouseEvent("pointerdown", { button: _primaryButton }),
        new page.Window.MouseEvent("click", { detail: _pointerClickDetail }),
        new page.Window.MouseEvent("click", { detail: _keyboardClickDetail }),
    ];
    events.forEach(event => {
        button.dispatchEvent(event);
    });
    Assert.deepEqual(page.Reports(), [
        { Kind: "Report", Version: 1, Sequence: 1, Report: _clickedButton },
        { Kind: "Report", Version: 1, Sequence: 2, Report: _clickedButton },
    ]);
});

await test("SetText and SetTitle insert their text as text, never as markup", () => {
    const page = new Page(_buttonWindow);
    const markup = "<b>bold</b>";
    page.Apply([{ Kind: "SetText", Node: 3, Text: markup }, { Kind: "SetTitle", Node: 5, Title: markup }]);
    const caption = page.Find(_captionSelector);
    Assert.equal(caption.textContent, markup);
    Assert.equal(caption.childElementCount, 0);
    Assert.equal(page.Window.document.title, markup);
});

await test("SetShown hides a node that stays drawn, and SetEnabled keeps a node from taking input", () => {
    const page = new Page(_buttonWindow);
    const button = page.Button();
    const container = page.Find("[data-shape=Container]");
    page.Apply([
        { Kind: "SetShown", Node: 2, Shown: false },
        { Kind: "SetEnabled", Node: 2, Enabled: false },
        { Kind: "SetEnabled", Node: 4, Enabled: false },
    ]);
    Assert.equal(button.hidden, true);
    Assert.equal(button.disabled, true);
    Assert.equal(container.hasAttribute("inert"), true);
    page.Apply([{ Kind: "SetShown", Node: 2, Shown: true }, { Kind: "SetEnabled", Node: 2, Enabled: true }]);
    Assert.equal(page.Button(), button);
    Assert.equal(button.hidden, false);
    Assert.equal(button.disabled, false);
});