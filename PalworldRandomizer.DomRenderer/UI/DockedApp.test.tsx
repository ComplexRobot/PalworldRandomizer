import Assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { act, cleanup, fireEvent, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { AddAreaSizes } from "./Docking/TestAreaSize.ts";
import { CurrentText, VisitEach } from "./History/TestHistory.ts";
import { PageOf, PercentsOf } from "./Pages/TestPages.ts";
import { AddPopovers } from "./PopUps/TestPopovers.ts";
import { BackButton, ForwardButton } from "./Shared/MouseButtons.ts";
import { HasFocus } from "./Shared/TestFocus.ts";
import { AddLayout } from "./Shared/TestLayout.ts";
import { OpenMenusByKey } from "./Shortcuts/MenuKey.ts";
import { TabElementId } from "./Tabs/TabElementId.ts";
import { DrawApp } from "./TestApp.tsx";

/** What a screen reader tells of a tab at the left edge. */
const _leftText = "Docked at the left edge of the window";

/** The rows in the menu of a tab that dock it at an edge or bring it back to the middle. */
const _dockLeft = "Dock left";
const _dockRight = "Dock right";
const _dockTop = "Dock top";
const _dockBottom = "Dock bottom";
const _undock = "Undock";

/** The element of the tab of the number. */
function TabOf(id: number): HTMLElement {
    const tab = document.getElementById(TabElementId(id));
    Assert.ok(tab);
    return tab;
}

/** The search box in the page of the tab of the number. */
function BoxOf(id: number): HTMLInputElement {
    const box = PageOf(id).querySelector("input");
    Assert.ok(box);
    return box;
}

/** The numbers of the tabs whose pages show. */
function ShownIds(): readonly number[] {
    const shown = screen.getAllByRole("tabpanel");
    return [1, 2, 3].filter(id => shown.includes(PageOf(id)));
}

/** The numbers of the tabs whose pages wear the mark of the page in use, which shows only beside another page. */
function MarkedIds(): readonly number[] {
    return [1, 2, 3].filter(id => PageOf(id).matches("[data-is-divided=true] > [data-in-use=true] > .page"));
}

/** Picks the row of the name in the menu that a right-click on the tab of the number opens. */
async function PickRow(id: number, name: string): Promise<void> {
    await userEvent.pointer({ keys: "[MouseRight]", target: TabOf(id) });
    await userEvent.click(screen.getByRole("menuitem", { name }));
}

/** Opens the menu of the tab of the number by the keyboard, and picks the row of the name by it too. */
async function PickRowByKeys(id: number, name: string): Promise<void> {
    TabOf(id).focus();
    fireEvent.contextMenu(TabOf(id));
    screen.getByRole("menuitem", { name }).focus();
    await userEvent.keyboard("{Enter}");
}

AddPopovers();
beforeEach(AddLayout);
afterEach(cleanup);

await test("the menu docks a tab at each edge and brings it back, and its page shows there", async () => {
    DrawApp();
    Assert.deepEqual([ShownIds(), MarkedIds()], [[3], []]);
    const places: readonly (readonly [string, readonly number[], readonly number[]])[] = [
        [_dockLeft, [0, 0, 33, 100], [33, 0, 67, 100]],
        [_dockRight, [67, 0, 33, 100], [0, 0, 67, 100]],
        [_dockTop, [0, 0, 100, 33], [0, 33, 100, 67]],
        [_dockBottom, [0, 67, 100, 33], [0, 0, 100, 67]],
    ];

    for (const [row, docked, middle] of places) {
        await PickRow(1, row);
        Assert.deepEqual([ShownIds(), MarkedIds()], [[1, 3], [3]], row);
        Assert.deepEqual([PercentsOf(1), PercentsOf(3)], [docked, middle], row);
    }

    await PickRow(1, _undock);
    Assert.deepEqual([ShownIds(), MarkedIds(), PercentsOf(1)], [[1], [], [0, 0, 100, 100]]);
});

await test("a tab gets a third while a closed docked one can come back, which then has its former place", async () => {
    const tabs = DrawApp();
    await PickRow(1, _dockLeft);
    act(() => {
        tabs.Close(1);
    });
    await PickRow(2, _dockRight);
    const beside = [PercentsOf(2), PercentsOf(3)];
    act(() => {
        tabs.Restore(1);
    });
    Assert.deepEqual(beside, [[67, 0, 33, 100], [0, 0, 67, 100]]);
    Assert.deepEqual([ShownIds(), PercentsOf(1)], [[1, 2, 3], [0, 0, 22, 100]]);
});

await test("no page moves in the document or is drawn anew, and each keeps its text and its selection", async () => {
    const tabs = DrawApp();
    const pages = [1, 2, 3].map(PageOf);
    const changes: MutationRecord[] = [];
    const observer = new MutationObserver(records => {
        changes.push(...records);
    });
    const area = document.querySelector(".page-area");
    Assert.ok(area);
    act(() => {
        tabs.SearchIn(3, "pals");
    });
    BoxOf(3).setSelectionRange(1, 3);
    observer.observe(area, { childList: true });
    await PickRow(1, _dockLeft);
    await PickRow(3, _dockTop);
    await PickRow(1, _undock);
    await PickRow(3, _undock);
    changes.push(...observer.takeRecords());
    observer.disconnect();
    Assert.equal(changes.length, 0);
    Assert.ok(pages.every((page, place) => page === PageOf(place + 1)));
    const { value, selectionStart: start, selectionEnd: end } = BoxOf(3);
    Assert.deepEqual([value, start, end], ["pals", 1, 3]);
    Assert.equal(tabs.State.getState().SelectedId, 3);
});

await test("a docked tab keeps its place in the strip, which marks it and tells its edge", async () => {
    DrawApp();
    const before = screen.getAllByRole("tab");
    await PickRow(2, _dockLeft);
    const docked = screen.getByRole("tab", { description: _leftText });
    Assert.ok(docked === TabOf(2));
    Assert.equal(docked.querySelectorAll(".docked-mark[data-edge=Left]").length, 1);
    Assert.ok(screen.getAllByRole("tab").every((tab, place) => tab === before[place]));
    await PickRow(2, _undock);
    Assert.equal(screen.queryByRole("tab", { description: _leftText }), null);
    Assert.equal(document.querySelectorAll(".docked-mark").length, 0);
});

await test("a window too small for all pages shows the one in use alone, and a larger one all again", async () => {
    const reportSize = AddAreaSizes();
    const tabs = DrawApp();
    await PickRow(1, _dockLeft);
    const { Arrangement: before } = tabs.State.getState();
    reportSize(39, 50);
    Assert.deepEqual([ShownIds(), MarkedIds(), PercentsOf(3)], [[3], [], [0, 0, 100, 100]]);
    await userEvent.click(TabOf(1));
    Assert.deepEqual([ShownIds(), MarkedIds(), PercentsOf(1)], [[1], [], [0, 0, 100, 100]]);
    Assert.equal(TabOf(1).querySelectorAll(".docked-mark[data-edge=Left]").length, 1);
    Assert.ok(HasFocus(BoxOf(1)));
    reportSize(40, 50);
    Assert.deepEqual([ShownIds(), MarkedIds()], [[1, 3], [1]]);
    Assert.deepEqual([PercentsOf(1), PercentsOf(3)], [[0, 0, 50, 100], [50, 0, 50, 100]]);
    Assert.ok(HasFocus(BoxOf(1)));
    Assert.equal(tabs.State.getState().Arrangement, before);
});

await test("a click in a page brings it into use with the focus where the click put it", async () => {
    const tabs = DrawApp();
    await PickRow(1, _dockLeft);
    Assert.ok(HasFocus(BoxOf(3)));
    await userEvent.click(BoxOf(1));
    Assert.deepEqual([tabs.State.getState().SelectedId, MarkedIds()], [1, [1]]);
    Assert.ok(HasFocus(BoxOf(1)));
    await userEvent.click(PageOf(3));
    Assert.deepEqual([tabs.State.getState().SelectedId, MarkedIds()], [3, [3]]);
    Assert.ok(HasFocus(PageOf(3)));
});

await test("a focus that moves into a page brings it into use", async () => {
    const tabs = DrawApp();
    await PickRow(1, _dockRight);
    act(() => {
        BoxOf(1).focus();
    });
    Assert.deepEqual([tabs.State.getState().SelectedId, MarkedIds()], [1, [1]]);
    Assert.ok(HasFocus(BoxOf(1)));
});

await test("a side button of the mouse over another page leaves the page in use and the focus", async () => {
    const tabs = DrawApp();
    await PickRow(1, _dockLeft);
    [BackButton, ForwardButton].forEach(button => {
        const press: MouseEventInit = { button };
        Assert.equal(fireEvent.mouseDown(BoxOf(1), press), false);
    });
    Assert.equal(tabs.State.getState().SelectedId, 3);
    Assert.ok(HasFocus(BoxOf(3)));
});

await test("the back button acts on the page in use, and shows while another page has a way back", async () => {
    const tabs = DrawApp();
    await PickRow(1, _dockLeft);
    act(() => {
        VisitEach(tabs, ["Second"]);
    });
    const back = screen.getByRole<HTMLButtonElement>("button", { name: "Back" });
    Assert.equal(back.disabled, true);
    await userEvent.click(BoxOf(1));
    Assert.deepEqual([back.disabled, CurrentText(tabs)], [false, "Second"]);
    await userEvent.click(back);
    Assert.deepEqual([back.disabled, CurrentText(tabs), tabs.State.getState().SelectedId], [true, null, 1]);
});

await test("an undocked tab gives its page the focus after a click, and keeps it after a key", async () => {
    const tabs = DrawApp();
    await PickRow(1, _dockLeft);
    await PickRow(1, _undock);
    Assert.deepEqual([tabs.State.getState().SelectedId, ShownIds()], [1, [1]]);
    Assert.ok(HasFocus(BoxOf(1)));
    await PickRowByKeys(2, _dockLeft);
    Assert.deepEqual([tabs.State.getState().SelectedId, ShownIds()], [1, [1, 2]]);
    Assert.ok(HasFocus(TabOf(2)));
    await PickRowByKeys(2, _undock);
    Assert.deepEqual([tabs.State.getState().SelectedId, ShownIds()], [2, [2]]);
    Assert.ok(HasFocus(TabOf(2)));
});

await test("a press of the mouse on the selected tab with the focus gives it to the page", async () => {
    DrawApp();
    TabOf(3).focus();
    await userEvent.click(TabOf(3));
    Assert.ok(HasFocus(BoxOf(3)));
    TabOf(3).focus();
    await PickRow(3, _dockLeft);
    Assert.ok(HasFocus(BoxOf(3)));
});

await test("Control and Return open the menu of a tab on a Mac, and leave a text box alone", async () => {
    const tabs = DrawApp();
    OpenMenusByKey(document);
    const press: KeyboardEventInit = { key: "Enter", code: "Enter", ctrlKey: true };
    const repeated: KeyboardEventInit = { ...press, repeat: true };
    Assert.equal(fireEvent.keyDown(BoxOf(3), press), true);
    Assert.equal(fireEvent.keyDown(TabOf(1), repeated), false);
    Assert.equal(screen.queryByRole("menu"), null);
    TabOf(1).focus();
    await userEvent.keyboard("{Control>}{Enter}{/Control}");
    Assert.ok(HasFocus(screen.getByRole("menuitem", { name: "New tab" })));
    screen.getByRole("menuitem", { name: _dockLeft }).focus();
    await userEvent.keyboard("{Enter}");
    Assert.deepEqual([tabs.State.getState().SelectedId, ShownIds()], [3, [1, 3]]);
});