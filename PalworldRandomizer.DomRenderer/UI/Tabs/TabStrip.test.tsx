import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { TabCommands } from "./TabCommands.ts";
import { TabStrip } from "./TabStrip.tsx";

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

afterEach(cleanup);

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

await test("a double-click counts on the empty space of the strip and not on a tab", async () => {
    const onDoubleClick = mock.fn();
    DrawThreeTabs(onDoubleClick);
    await userEvent.dblClick(TabAt(0));
    Assert.equal(onDoubleClick.mock.callCount(), 0);
    const [space] = document.getElementsByClassName("empty-space");
    Assert.ok(space);
    await userEvent.dblClick(space);
    Assert.equal(onDoubleClick.mock.callCount(), 1);
});