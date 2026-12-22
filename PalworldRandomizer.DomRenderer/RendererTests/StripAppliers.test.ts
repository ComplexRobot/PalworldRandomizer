import Assert from "node:assert/strict";
import { test } from "node:test";
import { EntryListSelector, EntryOffset, MakeTab, NextNode, StripPage, TabsWindow } from "./StripPage.ts";
import { Messages, type Page, PrimaryButton } from "./TestPage.ts";

/** The pointer button whose release on a tab closes it, the middle one. */
const _middleButton = 1;

/** The bit of the property buttons of a mouse event that is set while the primary button is down. */
const _primaryButtonBit = 1;

/** The pointer that the tests press in the strip. */
const _pointer = 7;

/** The custom properties of the root element that hold the room for the window buttons at each end of the strip. */
const _windowButtonRoomProperties = { Left: "--window-button-room-left", Right: "--window-button-room-right" } as const;

/** A box at the left and the top with the width and the height, as getBoundingClientRect gives it. */
function Box(left: number, top: number, width: number, height: number): DOMRect {
    return { left, top, width, height, x: left, y: top, right: left + width, bottom: top + height, toJSON: () => ({}) };
}

/** Makes getBoundingClientRect of the element give the box. */
function SetBox(element: Element, box: DOMRect): void {
    element.getBoundingClientRect = () => box;
}

/** The name of the element to assistive technology: its label, or the texts in it that are not hidden from it. */
function AccessibleName(element: Element): string {
    const texts = Array.from(element.querySelectorAll(":not([aria-hidden=true])"))
        .filter(part => part.childElementCount === 0).map(part => part.textContent);
    return element.getAttribute("aria-label") ?? texts.join(" ");
}

/**
 * The tabs and the buttons in the list of the entries in their order, each as its role and its name, a tab also with
 * its selected state.
 */
function StripControls(page: Page): readonly string[] {
    return Array.from(page.Find(EntryListSelector).querySelectorAll("[role], button")).map(control => {
        const role = control.getAttribute("role") ?? control.localName;
        const selected = control.getAttribute("aria-selected");
        return [role, AccessibleName(control), ...selected === null ? [] : [selected]].join(" ");
    });
}

await test("the strip is a named list of tabs with the close button beside each tab, and of named buttons", () => {
    const { Page: page } = new StripPage(TabsWindow);
    const list = page.Find(EntryListSelector);
    Assert.equal(list.getAttribute("role"), "tablist");
    Assert.equal(page.Body.querySelectorAll("[role=tablist]").length, 1);
    Assert.equal(list.getAttribute("aria-label"), "Open tabs");
    Assert.deepEqual(StripControls(page),
        ["tab Map true", "button Close tab", "tab Pals false", "button Close tab", "button New tab"]);
    Assert.equal(page.Body.querySelector("[role=tab] button"), null);
});

await test("the tabs keep their roles, names and one selected tab after select, add, close and reorder", () => {
    const { Page: page } = new StripPage(TabsWindow);
    const [first, second] = Array.from(page.Body.querySelectorAll("[role=tab]"));
    page.Apply([{ Kind: "SetSelected", Node: 7, Selected: false }, { Kind: "SetSelected", Node: 14, Selected: true }]);
    Assert.deepEqual(StripControls(page),
        ["tab Map false", "button Close tab", "tab Pals true", "button Close tab", "button New tab"]);
    const added = NextNode + EntryOffset;
    page.Apply([
        ...MakeTab(NextNode, "Items"),
        { Kind: "SetEntries", Node: 23, Entries: [7, 14, added, 16] },
        { Kind: "SetSelected", Node: 14, Selected: false },
        { Kind: "SetSelected", Node: added, Selected: true },
    ]);
    Assert.deepEqual(StripControls(page), ["tab Map false", "button Close tab", "tab Pals false", "button Close tab",
        "tab Items true", "button Close tab", "button New tab"]);
    page.Apply([{ Kind: "SetEntries", Node: 23, Entries: [20, 14, added, 16] }]);
    Assert.deepEqual(StripControls(page), ["button Undo", "tab Pals false", "button Close tab", "tab Items true",
        "button Close tab", "button New tab"]);
    page.Apply([{ Kind: "SetEntries", Node: 23, Entries: [added, 7, 14, 16] }]);
    Assert.deepEqual(StripControls(page), ["tab Items true", "button Close tab", "tab Map false", "button Close tab",
        "tab Pals false", "button Close tab", "button New tab"]);
    Assert.deepEqual(Array.from(page.Body.querySelectorAll("[role=tab]")).slice(1), [first, second]);
});

await test("the texts of another language rename the list of the tabs, a tab and the buttons in place", () => {
    const { Page: page } = new StripPage(TabsWindow);
    const list = page.Find(EntryListSelector);
    const elements = Array.from(list.querySelectorAll("*"));
    page.Apply([
        { Kind: "SetAccessibleName", Node: 23, Name: "Offene Tabs" },
        { Kind: "SetText", Node: 2, Text: "Karte" },
        { Kind: "SetAccessibleName", Node: 5, Name: "Tab <b>zu</b>" },
        { Kind: "SetAccessibleName", Node: 15, Name: "Neuer Tab" },
    ]);
    Assert.equal(list.getAttribute("aria-label"), "Offene Tabs");
    Assert.deepEqual(StripControls(page), ["tab Karte true", "button Tab <b>zu</b>", "tab Pals false",
        "button Close tab", "button Neuer Tab"]);
    Assert.deepEqual(Array.from(list.querySelectorAll("*")), elements);
});

await test("SetEntries that adds one entry to a tab strip makes one new element and keeps its siblings", () => {
    const { Page: page } = new StripPage();
    const list = page.Find(EntryListSelector);
    const siblings = Array.from(list.children);
    const elementCount = page.Body.querySelectorAll("*").length;
    const observer = page.Observe();
    page.Apply([
        { Kind: "MakeStripEntry", Node: 11, Content: 6 },
        { Kind: "SetEntries", Node: 9, Entries: [7, 8, 11] },
    ]);
    const records = observer.takeRecords();
    const added = records.flatMap(record => Array.from(record.addedNodes));
    const removed = records.flatMap(record => Array.from(record.removedNodes));
    // The new entry 11 brings into the document the text 6, which the first update made.
    Assert.equal(page.Body.querySelectorAll("*").length, elementCount + 2);
    Assert.equal(removed.length, 0);
    Assert.equal(added.length, 1);
    Assert.equal(added[0], list.children.item(2));
    Assert.equal(list.children.length, 3);
    siblings.forEach((sibling, index) => {
        Assert.equal(list.children.item(index), sibling);
    });
});

await test("a resize sends StripMeasured with the widths, each entry's size in entry order and the room", () => {
    const stripPage = new StripPage();
    const { Page: page, Layout: layout } = stripPage;
    const { Strip: strip, Leading: leading, Trailing: trailing, Entries: entries } = stripPage.Elements();
    const [first, second] = entries;
    Assert.ok(first && second);
    const rootStyle = page.Window.document.documentElement.style;
    rootStyle.setProperty(_windowButtonRoomProperties.Left, "72px");
    rootStyle.setProperty(_windowButtonRoomProperties.Right, "138px");
    SetBox(strip, Box(10, 20, 800, 36));
    SetBox(leading, Box(10, 20, 24, 24));
    SetBox(trailing, Box(600, 20, 60, 30));
    SetBox(first, Box(34, 20, 120.5, 36));
    SetBox(second, Box(154.5, 20, 90, 30));
    layout.Observer().Resize();
    Assert.deepEqual(page.Reports(), Messages([{
        Kind: "StripMeasured", Node: 9, Width: 800,
        Entries: [{ Node: 7, Width: 120.5, Height: 36 }, { Node: 8, Width: 90, Height: 30 }],
        WindowButtonsLeft: 72, WindowButtonsRight: 138, LeadingWidth: 24, TrailingWidth: 60,
    }]));
});

await test("StripMeasured gives the size of each entry and the width of each end with their margins", () => {
    const stripPage = new StripPage();
    const { Page: page, Layout: layout } = stripPage;
    const { Strip: strip, Leading: leading, Trailing: trailing, Entries: entries } = stripPage.Elements();
    const [first, second] = entries;
    Assert.ok(first && second);
    leading.style.margin = "0 4px 0 12px";
    first.style.margin = "2px 3px";
    SetBox(strip, Box(0, 0, 800, 36));
    SetBox(leading, Box(12, 8, 20, 20));
    SetBox(trailing, Box(600, 0, 60, 30));
    SetBox(first, Box(39, 2, 120, 32));
    SetBox(second, Box(162, 0, 90, 30));
    layout.Observer().Resize();
    Assert.deepEqual(page.Reports(), Messages([{
        Kind: "StripMeasured", Node: 9, Width: 800,
        Entries: [{ Node: 7, Width: 126, Height: 36 }, { Node: 8, Width: 90, Height: 30 }],
        WindowButtonsLeft: 0, WindowButtonsRight: 0, LeadingWidth: 36, TrailingWidth: 60,
    }]));
});

await test("SetEntries observes the strip, its ends and the entries in their new order, and no entry that left", () => {
    const stripPage = new StripPage();
    const { Page: page, Layout: layout } = stripPage;
    page.Apply([{ Kind: "SetEntries", Node: 9, Entries: [8] }, { Kind: "Discard", Nodes: [7, 4] }]);
    const { Strip: strip, Leading: leading, Trailing: trailing, Entries: entries } = stripPage.Elements();
    const observer = layout.Observer();
    Assert.equal(entries.length, 1);
    Assert.deepEqual(observer.Observed, new Set([strip, leading, trailing, ...entries]));
    page.Apply([{ Kind: "MakeStripEntry", Node: 11, Content: 6 }, { Kind: "SetEntries", Node: 9, Entries: [11, 8] }]);
    observer.Resize();
    Assert.deepEqual(page.Reports(), Messages([{
        Kind: "StripMeasured", Node: 9, Width: 0,
        Entries: [{ Node: 11, Width: 0, Height: 0 }, { Node: 8, Width: 0, Height: 0 }],
        WindowButtonsLeft: 0, WindowButtonsRight: 0, LeadingWidth: 0, TrailingWidth: 0,
    }]));
    Assert.equal(observer.Observed.size, 5);
});

await test("fonts that finish loading make the strip measure itself again", () => {
    const { Page: page, Layout: layout } = new StripPage();
    layout.Fonts.dispatchEvent(new page.Window.Event("loadingdone"));
    Assert.deepEqual(page.Reports(), Messages([{
        Kind: "StripMeasured", Node: 9, Width: 0,
        Entries: [{ Node: 7, Width: 0, Height: 0 }, { Node: 8, Width: 0, Height: 0 }],
        WindowButtonsLeft: 0, WindowButtonsRight: 0, LeadingWidth: 0, TrailingWidth: 0,
    }]));
});

await test("SetPlaces moves the entries and the trailing node to their places and sets the strip height", () => {
    const stripPage = new StripPage();
    stripPage.Page.Apply([{
        Kind: "SetPlaces", Node: 9, Height: 66, TrailingLeft: 602,
        Places: [
            { Node: 7, Left: 24, Top: 0, Width: 120, Height: 36 },
            { Node: 8, Left: 0, Top: 36, Width: 90, Height: 30 },
        ],
    }]);
    const { Strip: strip, Leading: leading, Trailing: trailing, Entries: entries } = stripPage.Elements();
    Assert.equal(strip.style.height, "66px");
    Assert.deepEqual([leading.style.left, leading.style.top], ["", "0px"]);
    Assert.deepEqual([trailing.style.left, trailing.style.top], ["602px", "0px"]);
    Assert.deepEqual(entries.map(entry => [entry.style.left, entry.style.top]), [["24px", "0px"], ["0px", "36px"]]);
    Assert.deepEqual(entries.map(entry => entry.style.height), ["", ""]);
    Assert.deepEqual(stripPage.Page.Reports(), []);
});

await test("the strip reports presses, moves, releases and the loss of the capture at points from its corner", () => {
    const stripPage = new StripPage();
    const { Strip: strip, Trailing: trailing, Entries: entries } = stripPage.Elements();
    const tab = entries[0]?.firstElementChild;
    const buttonText = trailing.firstElementChild;
    Assert.ok(tab && buttonText);
    SetBox(strip, Box(10, 20, 800, 36));
    stripPage.Mouse(tab, "mousedown", { button: PrimaryButton, detail: 2, clientX: 50, clientY: 30 });
    stripPage.Mouse(tab, "mousedown", { button: _middleButton, detail: 1, clientX: 50.5, clientY: 30 });
    stripPage.Mouse(buttonText, "mousedown", { button: PrimaryButton, detail: 1 });
    stripPage.Mouse(tab, "mousemove", { buttons: _primaryButtonBit, clientX: 60, clientY: 25 });
    stripPage.Mouse(tab, "mousemove", { buttons: 0, clientX: 5, clientY: 15 });
    stripPage.Mouse(tab, "mouseup", { button: _middleButton, clientX: 60, clientY: 25 });
    strip.dispatchEvent(new stripPage.Page.Window.Event("lostpointercapture"));
    Assert.deepEqual(stripPage.Page.Reports(), Messages([
        { Kind: "StripPressed", Node: 9, PointerButton: "Left", Left: 40, Top: 10, ClickCount: 2 },
        { Kind: "StripPressed", Node: 9, PointerButton: "Middle", Left: 40.5, Top: 10, ClickCount: 1 },
        { Kind: "StripMoved", Node: 9, Left: 50, Top: 5, LeftButtonDown: true },
        { Kind: "StripMoved", Node: 9, Left: -5, Top: -5, LeftButtonDown: false },
        { Kind: "StripReleased", Node: 9, PointerButton: "Middle", Left: 50, Top: 5 },
        { Kind: "StripCaptureLost", Node: 9 },
    ]));
});

await test("CapturePointer captures the pointer that went down in the strip last, or reports the capture lost", () => {
    const stripPage = new StripPage();
    const { Page: page } = stripPage;
    const { Strip: strip, Entries: entries } = stripPage.Elements();
    const captured: number[] = [];
    strip.setPointerCapture = pointer => {
        captured.push(pointer);
    };
    const press = new page.Window.MouseEvent("pointerdown", { bubbles: true });
    Object.defineProperty(press, "pointerId", { value: _pointer });
    page.Apply([{ Kind: "CapturePointer", Node: 9 }]);
    entries[0]?.dispatchEvent(press);
    page.Apply([{ Kind: "CapturePointer", Node: 9 }]);
    Assert.deepEqual(captured, [_pointer]);
    strip.setPointerCapture = () => {
        throw new page.Window.DOMException("The pointer is not down", "NotFoundError");
    };
    page.Apply([{ Kind: "CapturePointer", Node: 9 }]);
    const captureLost = { Kind: "StripCaptureLost", Node: 9 };
    Assert.deepEqual(page.Reports(), Messages([captureLost, captureLost]));
});

await test("Discard of the strip releases its resize observer, its font listener and its pointer listeners", () => {
    const stripPage = new StripPage();
    const { Page: page, Layout: layout } = stripPage;
    const { Strip: strip } = stripPage.Elements();
    page.Apply([{ Kind: "Discard", Nodes: [10, 9] }]);
    layout.Fonts.dispatchEvent(new page.Window.Event("loadingdone"));
    stripPage.Mouse(strip, "mousedown", { button: PrimaryButton, detail: 1 });
    stripPage.Mouse(strip, "mousemove", { buttons: 0 });
    Assert.equal(layout.Observer().Observed.size, 0);
    Assert.equal(strip.isConnected, false);
    Assert.deepEqual(page.Reports(), []);
});