import Assert from "node:assert/strict";
import { test } from "node:test";
import { EntryOffset, MakeTab, NextNode, StripPage, TabsWindow } from "./StripPage.ts";
import { Messages, PrimaryButton } from "./TestPage.ts";

/** The selector of the tab in the entry at the place, counted from 1, of the list of the entries. */
function TabAt(place: number): string {
    return `[data-shape=StripEntry]:nth-child(${String(place)}) [role=tab]`;
}

/** The selector of the first close button. */
const _closeButton = "[aria-label='Close tab']";

/** The selector of the Undo item, the button of the strip that shows a text. */
const _undoItem = "[data-role=StripButton]:has([data-shape=Text])";

/** The selector of the plus. */
const _plus = "[aria-label='New tab']";

/** The properties of the mouse events of one click by the primary pointer button. */
function OneClick(): MouseEventInit {
    return { button: PrimaryButton, detail: 1 };
}

/** The report of a click on the node. */
function Clicked(node: number): unknown {
    return { Kind: "Clicked", Node: node };
}

/** Whether the report, read as JSON, tells of the release of a pointer button in the strip. */
function IsRelease(report: unknown): boolean {
    return (report as { readonly Kind: unknown }).Kind === "StripReleased";
}

/** The operation that puts the entries into the strip. */
function SetEntries(...entries: readonly number[]): unknown {
    return { Kind: "SetEntries", Node: 23, Entries: entries };
}

/** A page whose strip shows the tabs Map and Pals with the entries 7 and 14, the Undo item 20 and the plus 16. */
function PageWithUndoItem(): StripPage {
    return new StripPage([...TabsWindow, SetEntries(7, 14, 20, 16)]);
}

await test("a click without a press of a pointer acts once on each control of the strip", () => {
    const stripPage = PageWithUndoItem();
    [TabAt(2), _closeButton, _undoItem, _plus].forEach(selector => {
        stripPage.Html(stripPage.Page.Find(selector)).click();
    });
    Assert.deepEqual(stripPage.Page.Reports(), Messages([Clicked(14), Clicked(5), Clicked(20), Clicked(16)]));
});

await test("a click of the mouse acts once on each control of the strip, on the press", () => {
    const stripPage = PageWithUndoItem();
    const { Page: page } = stripPage;
    const press = { Kind: "StripPressed", Node: 23, PointerButton: "Left", Left: 0, Top: 0, ClickCount: 1 };
    const actions = [TabAt(2), _closeButton, _undoItem, _plus].map(selector => {
        const control = page.Find(selector);
        const sent = page.Sent.length;
        ["pointerdown", "mousedown", "mouseup", "click"].forEach(type => {
            stripPage.Mouse(control, type, OneClick());
        });
        return page.Sent.slice(sent).map(message => (JSON.parse(message) as { readonly Report: unknown }).Report)
            .filter(report => !IsRelease(report));
    });
    Assert.deepEqual(actions, [[press], [Clicked(5)], [press], [press]]);
});

await test("the press and the click of assistive technology in Chromium act once on a tab, as a click", () => {
    const stripPage = new StripPage(TabsWindow);
    const tab = stripPage.Page.Find(TabAt(2));
    stripPage.Mouse(stripPage.Page.Find(TabAt(1)), "mousedown", OneClick());
    const sent = stripPage.Page.Sent.length;
    stripPage.Mouse(tab, "mousedown", { button: PrimaryButton, detail: 0 });
    stripPage.Mouse(tab, "click", OneClick());
    Assert.deepEqual(stripPage.Page.Reports().slice(sent), Messages([{}, Clicked(14)]).slice(1));
});

await test("the Tab key reaches the selected tab, no other tab, and every button of the strip", () => {
    const { Page: page } = PageWithUndoItem();
    /** The tabIndex of each control in the list of the entries, in their order. */
    const stops = (): readonly number[] => Array.from(page.Body.querySelectorAll<HTMLElement>(
        "[data-shape=StripEntry] button")).map(control => control.tabIndex);
    Assert.deepEqual(stops(), [0, 0, -1, 0, 0, 0]);
    page.Apply([{ Kind: "SetSelected", Node: 7, Selected: false }, { Kind: "SetSelected", Node: 14, Selected: true }]);
    Assert.deepEqual(stops(), [-1, 0, 0, 0, 0, 0]);
});

await test("the arrow keys, Home and End move the focus among the tabs and select none", () => {
    const stripPage = new StripPage(TabsWindow);
    const [first, second] = [stripPage.Page.Find(TabAt(1)), stripPage.Page.Find(TabAt(2))];
    stripPage.Focus(TabAt(1));
    const moves = [["ArrowRight", second], ["ArrowRight", first], ["ArrowLeft", second], ["ArrowLeft", first],
        ["End", second], ["Home", first]] as const;
    moves.forEach(([key, target]) => {
        Assert.equal(stripPage.Press(key), true, key);
        Assert.equal(stripPage.Focused(), target, key);
    });
    Assert.deepEqual(stripPage.Page.Reports(), []);
});

await test("Delete closes the focused tab once, also while it is held down", () => {
    const stripPage = new StripPage(TabsWindow);
    stripPage.Focus(TabAt(2));
    Assert.equal(stripPage.Press("Delete"), true);
    stripPage.Press("Delete", { repeat: true });
    Assert.deepEqual(stripPage.Page.Reports(), Messages([Clicked(12)]));
});

await test("the strip leaves alone the keys on its buttons, with a modifier key held and of the input policy", () => {
    const stripPage = new StripPage(TabsWindow);
    [_closeButton, _plus].forEach(selector => {
        const button = stripPage.Focus(selector);
        ["ArrowLeft", "End", "Delete"].forEach(key => {
            Assert.equal(stripPage.Press(key), false, key);
        });
        Assert.equal(stripPage.Focused(), button);
    });
    const tab = stripPage.Focus(TabAt(1));
    Assert.equal(stripPage.Press("ArrowRight", { altKey: true }), false);
    Assert.equal(stripPage.Press("Enter"), false);
    stripPage.Page.Apply([{
        Kind: "SetInputPolicy", KeyPresses: [{ Key: "Right", Modifiers: [] }], PointerButtons: [],
        TextDroppingModifiers: [], TextKeepingModifiers: [],
    }]);
    Assert.equal(stripPage.Press("ArrowRight"), true);
    Assert.equal(stripPage.Focused(), tab);
    Assert.deepEqual(stripPage.Page.Reports(), []);
});

await test("after a close by the keyboard the focus goes to the next tab, or to the button there without a tab", () => {
    const stripPage = PageWithUndoItem();
    const { Page: page } = stripPage;
    const second = page.Find(TabAt(2));
    stripPage.Focus(TabAt(1));
    stripPage.Press("Delete");
    page.Apply([SetEntries(20, 14, 16), { Kind: "Discard", Nodes: [7] }]);
    Assert.equal(stripPage.Focused(), second);
    stripPage.Press("Delete");
    page.Apply([SetEntries(20, 16), { Kind: "Discard", Nodes: [14] }]);
    Assert.equal(stripPage.Focused(), page.Find(_plus));
});

await test("after the close of the last tab in the strip the focus goes to the tab before it", () => {
    const stripPage = new StripPage(TabsWindow);
    stripPage.Focus(`${TabAt(2)} + ${_closeButton}`);
    stripPage.Press("Enter");
    stripPage.Page.Apply([SetEntries(7, 20, 16)]);
    Assert.equal(stripPage.Focused(), stripPage.Page.Find(TabAt(1)));
});

await test("a tab that comes back in the place of its Undo item takes the focus of the item", () => {
    const stripPage = new StripPage([...TabsWindow, SetEntries(20, 14, 16)]);
    stripPage.Focus(_undoItem);
    stripPage.Press("Enter");
    stripPage.Page.Apply([SetEntries(7, 14, 16)]);
    Assert.equal(stripPage.Focused(), stripPage.Page.Find(TabAt(1)));
});

await test("a close by the mouse moves the focus nowhere", () => {
    const stripPage = new StripPage(TabsWindow);
    stripPage.Mouse(stripPage.Focus(_closeButton), "mousedown", OneClick());
    stripPage.Page.Apply([SetEntries(14, 16)]);
    Assert.equal(stripPage.Focused(), stripPage.Page.Body);
});

await test("the focused control keeps the focus when entries are added, moved and closed around it", () => {
    const stripPage = new StripPage(TabsWindow);
    const { Page: page } = stripPage;
    const added = NextNode + EntryOffset;
    const close = stripPage.Focus(_closeButton);
    const updates = [
        [...MakeTab(NextNode, "Items"), SetEntries(7, 14, added, 16)], [SetEntries(14, added, 7, 16)],
        [SetEntries(7, added, 14, 16)], [SetEntries(20, 7, 16)],
    ];
    updates.forEach(operations => {
        page.Apply(operations);
        Assert.equal(stripPage.Focused(), close);
    });
});