import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { TabCommands } from "./TabCommands.ts";
import { TabStrip } from "./TabStrip.tsx";

/** The width of each entry of the strip, which jsdom does not lay out. */
const _entryWidth = 100;

/** A place of the pointer, as user-event takes it. */
type PointerPlace = Exclude<Parameters<typeof userEvent.pointer>[0], string | readonly unknown[]>;

/** Draws the strip of a window with the tabs 1, 2 and 3, of which 3 is selected. */
function DrawThreeTabs(onEmptySpaceDoubleClick = mock.fn()): TabCommands {
    const tabs = new TabCommands();
    tabs.Add();
    tabs.Add();
    const texts = {
        NewTabPageName: "New Tab", CloseTabButtonName: "Close tab", NewTabButtonName: "New tab",
        TabListName: "Open tabs", UndoClosedTab: "Undo",
    };
    render(<TabStrip Tabs={tabs} Texts={texts} OnEmptySpaceDoubleClick={onEmptySpaceDoubleClick} />);
    return tabs;
}

/** The tab at the place, counted from 0. */
function TabAt(place: number): HTMLElement {
    const tab = screen.getAllByRole("tab")[place];
    Assert.ok(tab);
    return tab;
}

/** The numbers of the open tabs and that of the selected one. */
function OpenAndSelected(tabs: TabCommands): readonly [readonly number[], number] {
    const state = tabs.State.getState();
    return [state.Tabs.map(tab => tab.Id).filter(id => !state.ClosedIds.includes(id)), state.SelectedId];
}

/** The place of the tab with the keyboard focus, or -1 when no tab has it. */
function FocusedPlace(): number {
    return screen.getAllByRole("tab").findIndex(tab => tab === document.activeElement);
}

/** Puts the entries of the strip side by side in one row, each at its place among the others. */
function LayOutEntries(): void {
    mock.method(Element.prototype, "getBoundingClientRect", function (this: Element) {
        const place = Array.from(this.parentElement?.children ?? []).indexOf(this);
        return new DOMRect(place * _entryWidth, 0, _entryWidth, _entryWidth);
    });
}

/** The pointer on the entry at the place, at the fraction of its width. */
function Over(place: number, across: number): PointerPlace {
    const target = screen.getByRole("tablist").children[place];
    Assert.ok(target);
    return { target: target.querySelector("button") ?? target, coords: { clientX: (place + across) * _entryWidth } };
}

afterEach(() => {
    cleanup();
    mock.restoreAll();
});

await test("the strip shows each tab, and the Tab key reaches the selected one alone", () => {
    DrawThreeTabs();
    const tabs = screen.getAllByRole("tab");
    Assert.deepEqual(tabs.map(tab => tab.getAttribute("aria-selected")), ["false", "false", "true"]);
    Assert.deepEqual(tabs.map(tab => tab.tabIndex), [-1, -1, 0]);
});

await test("the press of the left button selects a tab, and its release does not act again", async () => {
    const tabs = DrawThreeTabs();
    const user = userEvent.setup();
    await user.pointer({ keys: "[MouseLeft>]", target: TabAt(0) });
    Assert.equal(tabs.State.getState().SelectedId, 1);
    act(() => {
        tabs.Select(2);
    });
    await user.pointer("[/MouseLeft]");
    Assert.equal(tabs.State.getState().SelectedId, 2);
});

await test("a click without a press, as assistive technology makes it, selects a tab", () => {
    const tabs = DrawThreeTabs();
    act(() => {
        TabAt(1).click();
    });
    Assert.equal(tabs.State.getState().SelectedId, 2);
});

await test("one click on the plus adds one tab", async () => {
    const tabs = DrawThreeTabs();
    await userEvent.click(screen.getByRole("button", { name: "New tab" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3, 4], 4]);
});

await test("the X closes its tab without selecting it, and the Undo item in its place brings it back", async () => {
    const tabs = DrawThreeTabs();
    const [close] = screen.getAllByRole("button", { name: "Close tab" });
    Assert.ok(close);
    await userEvent.click(close);
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 1]);
});

await test("a middle click closes a tab without selecting it, and the tab can come back", async () => {
    const tabs = DrawThreeTabs();
    await userEvent.pointer({ keys: "[MouseMiddle]", target: TabAt(0) });
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 1]);
});

await test("Left, Right, Home and End move the focus among the tabs, and Enter selects the focused one", async () => {
    const tabs = DrawThreeTabs();
    TabAt(2).focus();
    await userEvent.keyboard("{ArrowRight}");
    Assert.equal(FocusedPlace(), 0);
    await userEvent.keyboard("{ArrowLeft}");
    Assert.equal(FocusedPlace(), 2);
    await userEvent.keyboard("{Home}");
    Assert.equal(FocusedPlace(), 0);
    await userEvent.keyboard("{End}{ArrowLeft}");
    Assert.equal(FocusedPlace(), 1);
    Assert.equal(tabs.State.getState().SelectedId, 3);
    await userEvent.keyboard("{Enter}");
    Assert.equal(tabs.State.getState().SelectedId, 2);
});

await test("Delete, held down, closes the tab with the focus alone and leaves the focus in the strip", async () => {
    const tabs = DrawThreeTabs();
    TabAt(1).focus();
    await userEvent.keyboard("{Delete>3/}");
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 3], 3]);
    Assert.equal(FocusedPlace(), 1);
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 2]);
});

await test("a double-click counts on the empty space of the strip and not on a tab or the app icon", async () => {
    const onDoubleClick = mock.fn();
    DrawThreeTabs(onDoubleClick);
    await userEvent.dblClick(TabAt(0));
    Assert.equal(onDoubleClick.mock.callCount(), 0);
    const list = screen.getByRole("tablist");
    const strip = list.parentElement;
    const [icon] = document.getElementsByClassName("app-icon");
    Assert.ok(strip);
    Assert.ok(icon);
    await userEvent.dblClick(icon);
    Assert.equal(onDoubleClick.mock.callCount(), 0);
    await userEvent.dblClick(list);
    await userEvent.dblClick(strip);
    Assert.equal(onDoubleClick.mock.callCount(), 2);
});

await test("a dragged tab moves with the button down, keeps its element and stays after the release", async () => {
    const tabs = DrawThreeTabs();
    const user = userEvent.setup();
    const dragged = TabAt(0);
    LayOutEntries();
    await user.pointer([{ keys: "[MouseLeft>]", ...Over(0, 0.5) }, Over(1, 0.75)]);
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
    Assert.equal(TabAt(1), dragged);
    await user.pointer(["[/MouseLeft]", Over(2, 0.75)]);
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
});

await test("a drag goes on when the pressed tab loses the capture, and ends when the strip loses it", async () => {
    const tabs = DrawThreeTabs();
    const user = userEvent.setup();
    LayOutEntries();
    await user.pointer([{ keys: "[MouseLeft>]", ...Over(0, 0.5) }, Over(1, 0.25)]);
    fireEvent.lostPointerCapture(TabAt(0));
    await user.pointer(Over(1, 0.75));
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
    fireEvent.lostPointerCapture(screen.getByRole("tablist"));
    await user.pointer(Over(2, 0.75));
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
});

await test("closing the dragged tab ends the drag without an error", async () => {
    const tabs = DrawThreeTabs();
    const user = userEvent.setup();
    const onError = mock.fn();
    window.addEventListener("error", onError);
    LayOutEntries();
    await user.pointer([{ keys: "[MouseLeft>]", ...Over(1, 0.5) }, Over(1, 0.75)]);
    act(() => {
        tabs.Close();
    });
    await user.pointer(Over(2, 0.75));
    window.removeEventListener("error", onError);
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 3], 3]);
    Assert.deepEqual(tabs.State.getState().Tabs.map(tab => tab.Id), [1, 2, 3]);
    Assert.equal(onError.mock.callCount(), 0);
    act(() => {
        tabs.Restore();
    });
});

await test("a drag from an Undo item brings its tab back and moves nothing", async () => {
    const tabs = DrawThreeTabs();
    act(() => {
        tabs.Close(2);
    });
    LayOutEntries();
    await userEvent.pointer([{ keys: "[MouseLeft>]", ...Over(1, 0.5) }, Over(0, 0.25), "[/MouseLeft]"]);
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 2]);
});

await test("a drag from the plus adds one tab after the others and moves nothing", async () => {
    const tabs = DrawThreeTabs();
    LayOutEntries();
    await userEvent.pointer([{ keys: "[MouseLeft>]", ...Over(3, 0.5) }, Over(0, 0.25), "[/MouseLeft]"]);
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3, 4], 4]);
    Assert.equal(screen.getByRole("tablist").lastElementChild, screen.getByRole("button", { name: "New tab" }));
});