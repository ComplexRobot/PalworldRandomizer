import Assert from "node:assert/strict";
import { test } from "node:test";
import type * as jsdom from "jsdom";
import { ControlAppliers } from "../Renderer/ControlAppliers.ts";
import { CoreAppliers } from "../Renderer/CoreAppliers.ts";
import { DomRenderer } from "../Renderer/DomRenderer.ts";
import type { OperationAppliers } from "../Renderer/OperationAppliers.ts";
import { InvalidMessageError } from "../Wire/InvalidMessageError.ts";
import { NewWindow } from "./NewWindow.ts";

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

/** The appliers of the renderer core and the controls, with each operation that a later change draws failing it. */
const _appliers: OperationAppliers = {
    ...CoreAppliers,
    ...ControlAppliers,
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
/** The messages of the reports, numbered from 1 up in their order. */
function Messages(reports: readonly unknown[]): readonly unknown[] {
    return reports.map((report, index) => ({ Kind: "Report", Version: 1, Sequence: index + 1, Report: report }));
}

/**
 * The popovers of the elements of a page, which jsdom lacks. Each element gets the method togglePopover, which opens or
 * closes it as a browser does and then dispatches a toggle event, and Dismiss closes a popover as the browser does on
 * its own, such as on a click outside it.
 */
class Popovers {
    /** The open popovers. */
    private readonly _open = new Set<Element>();

    /** The constructor of the toggle events of the page. */
    private readonly _toggleEvent: typeof ToggleEvent;

    /** Gives each element of the page the method togglePopover. */
    public constructor(page: Page) {
        const view = page.Window.document.defaultView;
        Assert.ok(view, "The document of the page has no window");
        this._toggleEvent = view.ToggleEvent;
        /** Opens or closes the popover as the force asks, and returns whether it is open. */
        const toggle = (element: Element, force: boolean): boolean => {
            this.Toggle(element, force);
            return force;
        };
        Object.defineProperty(view.HTMLElement.prototype, "togglePopover", {
            value(this: HTMLElement, force: boolean): boolean {
                return toggle(this, force);
            },
        });
    }

    /** Whether the popover is open. */
    public IsOpen(element: Element): boolean {
        return this._open.has(element);
    }

    /** Closes the open popover as the browser does on its own. */
    public Dismiss(element: Element): void {
        Assert.ok(this.IsOpen(element), "Only an open popover can be dismissed");
        this.Toggle(element, false);
    }

    /** Opens or closes the popover as the force asks, with a toggle event when its state changes. */
    private Toggle(element: Element, force: boolean): void {
        if (this.IsOpen(element) === force) {
            return;
        }

        if (force) {
            this._open.add(element);
        } else {
            this._open.delete(element);
        }

        const oldState = force ? "closed" : "open";
        const newState = force ? "open" : "closed";
        element.dispatchEvent(new this._toggleEvent("toggle", { oldState, newState }));
    }
}

/**
 * A window that shows the layers 9, the button 2 with the symbol 1 and the pop-up 8 at its right edge. The pop-up holds
 * the pop-up list 7, whose rows are 4 and 6 with the texts 3 and 5, and the row 11 with the text 10 is not shown.
 */
const _popUpWindow = [
    { Kind: "MakeSymbol", Node: 1, Role: "SmallSymbol" },
    { Kind: "SetCharacter", Node: 1, Character: "\uE0A1" },
    { Kind: "MakeButton", Node: 2, Role: "FlatButton", Content: 1, ActivatesOnPress: false },
    { Kind: "MakeText", Node: 3, Role: "Plain" },
    { Kind: "SetText", Node: 3, Text: "first" },
    { Kind: "MakeListRow", Node: 4, Content: 3 },
    { Kind: "MakeText", Node: 5, Role: "Plain" },
    { Kind: "SetText", Node: 5, Text: "second" },
    { Kind: "MakeListRow", Node: 6, Content: 5 },
    { Kind: "MakePopUpList", Node: 7, Role: "Plain" },
    { Kind: "SetRows", Node: 7, Rows: [4, 6] },
    { Kind: "MakePopUp", Node: 8, Button: 2, List: 7, Alignment: "Right" },
    { Kind: "SetOpen", Node: 8, Open: false },
    { Kind: "MakeContainer", Node: 9, Role: "Plain", Direction: "Layers", Scrolls: false },
    { Kind: "SetChildren", Node: 9, Children: [Child(2, false), Child(8, false)] },
    { Kind: "MakeText", Node: 10, Role: "Plain" },
    { Kind: "SetText", Node: 10, Text: "third" },
    { Kind: "MakeListRow", Node: 11, Content: 10 },
    { Kind: "MakeWindow", Node: 12, Content: 9 },
] as const;

/** A page that shows the pop-up window, with the popovers that jsdom lacks. */
class PopUpPage {
    /** The page. */
    public readonly Page: Page;

    /** The popovers of the page. */
    public readonly Popovers: Popovers;

    /** The element of the pop-up 8. */
    public readonly PopUp: Element;

    /** The element of the pop-up list 7. */
    public readonly List: Element;

    /** Makes the page with the popovers and applies the operations of the pop-up window. */
    public constructor() {
        this.Page = new Page([]);
        this.Popovers = new Popovers(this.Page);
        this.Page.Apply(_popUpWindow);
        this.PopUp = this.Page.Find("[data-shape=PopUp]");
        this.List = this.Page.Find("[data-shape=PopUpList]");
    }
}

/** The report of the closing of the pop-up 8. */
const _closedPopUp = { Kind: "PopUpClosed", Node: 8 } as const;

/** A window that shows the text box 1. */
const _textBoxWindow = [
    { Kind: "MakeTextBox", Node: 1, Role: "Plain" },
    { Kind: "SetBoxText", Node: 1, Text: "Palworld" },
    { Kind: "SetPlaceholder", Node: 1, Placeholder: "Search" },
    { Kind: "MakeWindow", Node: 2, Content: 1 },
] as const;

/** The text box of the page, which must exist. */
function TextBox(page: Page): HTMLInputElement {
    const box = page.Body.querySelector("input");
    Assert.ok(box, "The body holds no text box");
    return box;
}

/** Counts from now on each write of the value of the text box, which still sets the value, and returns the count. */
function CountValueWrites(box: HTMLInputElement): () => number {
    const view = box.ownerDocument.defaultView;
    Assert.ok(view, "The document of the text box has no window");
    const prototype = view.HTMLInputElement.prototype;
    let writes = 0;
    Object.defineProperty(box, "value", {
        get(this: HTMLInputElement): unknown {
            return Reflect.get(prototype, "value", this);
        },
        set(this: HTMLInputElement, text: string) {
            writes++;
            Reflect.set(prototype, "value", text, this);
        },
    });
    return () => writes;
}

await test("a symbol shows its character and a picture the file of its name in the folder of the pictures", () => {
    const page = new Page([
        { Kind: "MakeSymbol", Node: 1, Role: "LargeSymbol" },
        { Kind: "SetCharacter", Node: 1, Character: "<b>\uE0A1</b>" },
        { Kind: "MakePicture", Node: 2, Role: "Flag" },
        { Kind: "SetPicture", Node: 2, Name: "Flags/de.png" },
        { Kind: "MakeContainer", Node: 3, Role: "TitleRow", Direction: "Horizontal", Scrolls: false },
        { Kind: "SetChildren", Node: 3, Children: [Child(1, false), Child(2, false)] },
        { Kind: "MakeWindow", Node: 4, Content: 3 },
    ]);
    const symbol = page.Find("[data-shape=Symbol][data-role=LargeSymbol]");
    Assert.equal(symbol.textContent, "<b>\uE0A1</b>");
    Assert.equal(symbol.childElementCount, 0);
    const picture = page.Find("[data-shape=Picture][data-role=Flag]");
    Assert.equal(picture.getAttribute("src"), "renderer/Pictures/Flags/de.png");
    Assert.equal(picture.getAttribute("alt"), "");
    Assert.equal(picture.getAttribute("draggable"), "false");
    page.Apply([
        { Kind: "SetCharacter", Node: 1, Character: "\uE0A2" },
        { Kind: "SetPicture", Node: 2, Name: "icon.ico" },
    ]);
    Assert.equal(page.Find("[data-shape=Symbol]"), symbol);
    Assert.equal(symbol.textContent, "\uE0A2");
    Assert.equal(picture.getAttribute("src"), "renderer/Pictures/icon.ico");
});

await test("a text box shows its text and placeholder, and SetEnabled keeps it from taking input", () => {
    const page = new Page(_textBoxWindow);
    const box = TextBox(page);
    Assert.equal(box.getAttribute("data-shape"), "TextBox");
    Assert.equal(box.type, "text");
    Assert.equal(box.value, "Palworld");
    Assert.equal(box.placeholder, "Search");
    page.Apply([
        { Kind: "SetBoxText", Node: 1, Text: "Pal" },
        { Kind: "SetPlaceholder", Node: 1, Placeholder: "Find" },
        { Kind: "SetEnabled", Node: 1, Enabled: false },
    ]);
    Assert.equal(box.value, "Pal");
    Assert.equal(box.placeholder, "Find");
    Assert.equal(box.disabled, true);
});

await test("SetBoxText with the text in the box writes no value and keeps the focus, caret and selection", () => {
    const page = new Page(_textBoxWindow);
    const box = TextBox(page);
    const writes = CountValueWrites(box);
    page.Apply([{ Kind: "Focus", Node: 1 }]);
    box.setSelectionRange(3, 5);
    page.Apply([{ Kind: "SetBoxText", Node: 1, Text: "Palworld" }]);
    Assert.equal(writes(), 0);
    Assert.equal(page.Window.document.activeElement, box);
    Assert.deepEqual([box.selectionStart, box.selectionEnd], [3, 5]);
    page.Apply([{ Kind: "SetBoxText", Node: 1, Text: "Pal" }]);
    Assert.equal(writes(), 1);
    Assert.equal(box.value, "Pal");
});

await test("an edit of the text box sends exactly one Edited report with the text that it left", () => {
    const page = new Page(_textBoxWindow);
    const box = TextBox(page);
    box.value = "Palworld <b>";
    box.dispatchEvent(new page.Window.InputEvent("input", { bubbles: true, inputType: "insertText", data: "<b>" }));
    Assert.deepEqual(page.Reports(), Messages([{ Kind: "Edited", Node: 1, Text: "Palworld <b>" }]));
});

await test("a context request on a button sends exactly one ContextRequested report and no browser menu", () => {
    const page = new Page(_buttonWindow);
    const request = new page.Window.MouseEvent("contextmenu", { bubbles: true, cancelable: true });
    page.Button().dispatchEvent(request);
    Assert.equal(request.defaultPrevented, true);
    Assert.deepEqual(page.Reports(), Messages([{ Kind: "ContextRequested", Node: 2 }]));
});

await test("a pop-up is a closed popover that holds a menu of native buttons in the order of its rows", () => {
    const { Page: page, Popovers: popovers, PopUp: popUp, List: list } = new PopUpPage();
    Assert.equal(popUp.getAttribute("popover"), "auto");
    Assert.equal(popUp.getAttribute("data-alignment"), "Right");
    Assert.equal(popUp.hasAttribute("data-open"), false);
    Assert.equal(popovers.IsOpen(popUp), false);
    Assert.equal(page.Find("[data-shape=Container]").lastElementChild, popUp);
    Assert.equal(popUp.firstElementChild, list);
    Assert.equal(list.getAttribute("role"), "menu");
    Assert.deepEqual(ChildTexts(list), ["first", "second"]);
    Array.from(list.children).forEach(row => {
        Assert.deepEqual([row.localName, row.getAttribute("type"), row.getAttribute("role")],
            ["button", "button", "menuitem"]);
        Assert.equal(row.getAttribute("data-shape"), "ListRow");
    });
});

await test("SetRows puts the rows in order in place of the rows before and keeps each element", () => {
    const { Page: page, List: list } = new PopUpPage();
    const [first, second] = Array.from(list.children);
    page.Apply([{ Kind: "SetRows", Node: 7, Rows: [6, 11, 4] }]);
    Assert.deepEqual(ChildTexts(list), ["second", "third", "first"]);
    Assert.equal(list.children.item(0), second);
    Assert.equal(list.children.item(2), first);
    page.Apply([{ Kind: "SetRows", Node: 7, Rows: [11] }]);
    Assert.deepEqual(ChildTexts(list), ["third"]);
    Assert.equal(first?.isConnected, false);
});

await test("a click on a row sends exactly one Clicked report of the row", () => {
    const { Page: page, List: list } = new PopUpPage();
    const row = list.lastElementChild;
    Assert.ok(row instanceof page.Window.HTMLButtonElement, "The last row is no button");
    row.click();
    Assert.deepEqual(page.Reports(), Messages([{ Kind: "Clicked", Node: 6 }]));
});

await test("SetOpen opens and closes a pop-up and sends no report", () => {
    const { Page: page, Popovers: popovers, PopUp: popUp } = new PopUpPage();
    page.Apply([{ Kind: "SetOpen", Node: 8, Open: true }]);
    Assert.equal(popovers.IsOpen(popUp), true);
    Assert.equal(popUp.hasAttribute("data-open"), true);
    page.Apply([{ Kind: "SetOpen", Node: 8, Open: false }]);
    Assert.equal(popovers.IsOpen(popUp), false);
    Assert.equal(popUp.hasAttribute("data-open"), false);
    Assert.deepEqual(page.Reports(), []);
});

await test("a pop-up that the browser closes on its own sends one PopUpClosed report, and SetOpen false none", () => {
    const { Page: page, Popovers: popovers, PopUp: popUp } = new PopUpPage();
    page.Apply([{ Kind: "SetOpen", Node: 8, Open: true }]);
    popovers.Dismiss(popUp);
    Assert.deepEqual(page.Reports(), Messages([_closedPopUp]));
    page.Apply([{ Kind: "SetOpen", Node: 8, Open: false }]);
    Assert.equal(popovers.IsOpen(popUp), false);
    Assert.deepEqual(page.Reports(), Messages([_closedPopUp]));
    page.Apply([{ Kind: "SetOpen", Node: 8, Open: true }]);
    popovers.Dismiss(popUp);
    Assert.deepEqual(page.Reports(), Messages([_closedPopUp, _closedPopUp]));
});