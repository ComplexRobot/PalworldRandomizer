import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { Profiler, type ProfilerOnRenderCallback } from "react";
import { TabCommands } from "./TabCommands.ts";
import { TabStrip } from "./TabStrip.tsx";

/** The width of each entry of the strip, which jsdom does not lay out. */
const _entryWidth = 100;

/** A place of the pointer, as user-event takes it. */
type PointerPlace = Exclude<Parameters<typeof userEvent.pointer>[0], string | readonly unknown[]>;

/** Draws the strip of a window with the tabs 1, 2 and 3, of which 3 is selected, and calls onDraw at each drawing. */
function DrawThreeTabs(onEmptySpaceDoubleClick = mock.fn(), onDraw: ProfilerOnRenderCallback = mock.fn()): TabCommands {
    const tabs = new TabCommands();
    tabs.Add();
    tabs.Add();
    const texts = {
        NewTabPageName: "New Tab", CloseTabButtonName: "Close tab", NewTabButtonName: "New tab",
        TabListName: "Open tabs", UndoClosedTab: "Undo", SettingsPageName: "Settings",
    };
    render(<Profiler id="Strip" onRender={onDraw}>
        <TabStrip Tabs={tabs} Texts={texts} OnEmptySpaceDoubleClick={onEmptySpaceDoubleClick} />
    </Profiler>);
    return tabs;
}

/** The tab at the place, counted from 0. */
function TabAt(place: number): HTMLElement {
    const tab = screen.getAllByRole("tab")[place];
    Assert.ok(tab);
    return tab;
}

/** The X of the open tab at the place, counted from 0. */
function CloseAt(place: number): HTMLElement {
    const close = screen.getAllByRole("button", { name: "Close tab New Tab" })[place];
    Assert.ok(close);
    return close;
}

/** The plus. */
function Plus(): HTMLElement {
    return screen.getByRole("button", { name: "New tab" });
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

/** Presses the key on the control and tells whether the browser would still do what it does on it. */
function KeepsDefault(control: HTMLElement, press: KeyboardEventInit): boolean {
    return fireEvent.keyDown(control, press);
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

await test("the Tab key passes the selected tab, its X and the plus alone", async () => {
    DrawThreeTabs();
    Assert.deepEqual(screen.getAllByRole("tab").map(tab => tab.getAttribute("aria-selected")),
        ["false", "false", "true"]);

    for (const [place, control] of [TabAt(2), CloseAt(2), Plus(), document.body].entries()) {
        await userEvent.tab();
        Assert.ok(document.activeElement === control, `press ${String(place + 1)}`);
    }
});

await test("the group beside the tab list owns each button of the strip, in their order", () => {
    const tabs = DrawThreeTabs();
    const group = screen.getByRole("group", { name: "Open tabs" });
    const list = screen.getByRole("tablist", { name: "Open tabs" });

    for (const second of ["close-tab-2", "undo-tab-2"]) {
        Assert.equal(group.getAttribute("aria-owns"), `close-tab-1 ${second} close-tab-3 new-tab`);
        Assert.equal(Array.from(list.querySelectorAll("button:not([role=tab])"), button => button.id).join(" "),
            group.getAttribute("aria-owns"));
        act(() => {
            tabs.Close(2);
        });
    }

    act(() => {
        tabs.Restore();
    });
});

await test("the X goes by the title of its tab", () => {
    const tabs = DrawThreeTabs();
    act(() => {
        tabs.OpenPage(2, "Settings");
    });
    fireEvent.click(screen.getByRole("button", { name: "Close tab Settings" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 3], 3]);
    act(() => {
        tabs.Restore();
    });
});

await test("text in a search box does not draw the strip, and another page in a tab does", () => {
    const onDraw = mock.fn();
    const tabs = DrawThreeTabs(mock.fn(), onDraw);
    const drawn = onDraw.mock.callCount();
    act(() => {
        tabs.SearchIn(3, "pal");
    });
    Assert.equal(onDraw.mock.callCount(), drawn);
    act(() => {
        tabs.OpenPage(3, "Settings");
    });
    Assert.equal(onDraw.mock.callCount(), drawn + 1);
});

await test("the press of the left button selects a tab", async () => {
    const tabs = DrawThreeTabs();
    await userEvent.pointer({ keys: "[MouseLeft>]", target: TabAt(0) });
    Assert.equal(tabs.State.getState().SelectedId, 1);
});

await test("one click on the plus adds one tab", async () => {
    const tabs = DrawThreeTabs();
    await userEvent.click(Plus());
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3, 4], 4]);
});

await test("the X closes its tab without selecting it, and the Undo item in its place brings it back", async () => {
    const tabs = DrawThreeTabs();
    const close = CloseAt(0);
    await userEvent.click(close);
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 1]);
});

await test("the press of the left button on the X closes its tab, and the release closes no other", async () => {
    const tabs = DrawThreeTabs();
    const user = userEvent.setup();
    const close = CloseAt(0);
    await user.pointer({ keys: "[MouseLeft>]", target: close });
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
    act(() => {
        tabs.Restore();
    });
});

await test("a double click on an X closes its tab and leaves alone what then lies under the pointer", async () => {
    for (const below of [() => TabAt(1), () => CloseAt(1), Plus, () => screen.getByRole("tablist")]) {
        const onDoubleClick = mock.fn();
        const tabs = DrawThreeTabs(onDoubleClick);
        await userEvent.pointer([
            { keys: "[MouseLeft]", target: CloseAt(0) }, { keys: "[MouseLeft]", target: below() },
        ]);
        Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
        Assert.equal(onDoubleClick.mock.callCount(), 0);
        act(() => {
            tabs.Restore();
        });
        cleanup();
    }
});

await test("a click on one X right after a click on another closes both tabs", () => {
    const tabs = DrawThreeTabs();
    const press: MouseEventInit = { detail: 1 };
    [CloseAt(0), CloseAt(1)].forEach(close => {
        fireEvent.mouseDown(close, press);
    });
    Assert.deepEqual(OpenAndSelected(tabs), [[3], 3]);
    act(() => {
        tabs.Restore();
        tabs.Restore();
    });
});

await test("an Undo item leaves the screen 30 seconds after the close", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const tabs = DrawThreeTabs();
    act(() => {
        tabs.Close(2);
    });
    act(() => {
        context.mock.timers.tick(29_999);
    });
    Assert.ok(screen.queryByRole("button", { name: "Undo" }));
    act(() => {
        context.mock.timers.tick(1);
    });
    Assert.equal(screen.queryByRole("button", { name: "Undo" }), null);
    Assert.equal(screen.getAllByRole("tab").length, 2);
});

await test("a middle click closes a tab without selecting it, and the tab can come back", async () => {
    const tabs = DrawThreeTabs();
    await userEvent.pointer({ keys: "[MouseMiddle]", target: TabAt(0) });
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 1]);
});

await test("a middle press that began on another tab closes no tab where it ends", async () => {
    const tabs = DrawThreeTabs();
    await userEvent.pointer([
        { keys: "[MouseMiddle>]", target: TabAt(1) }, { target: TabAt(0) }, "[/MouseMiddle]",
    ]);
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 3]);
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

await test("Left, End and Delete on the X or the plus and an arrow with Alt on a tab keep their default", () => {
    const tabs = DrawThreeTabs();
    const close = CloseAt(0);
    [close, Plus()].forEach(button => {
        button.focus();
        ["ArrowLeft", "End", "Delete"].forEach(key => {
            Assert.equal(KeepsDefault(button, { key }), true, key);
        });
        Assert.ok(document.activeElement === button);
    });
    TabAt(0).focus();
    Assert.equal(KeepsDefault(TabAt(0), { key: "ArrowRight", altKey: true }), true);
    Assert.equal(FocusedPlace(), 0);
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 3]);
});

await test("a focused X keeps the focus while tabs are added, moved and closed around it", () => {
    const tabs = DrawThreeTabs();
    const close = CloseAt(0);
    close.focus();
    const changes = [() => {
        tabs.Add();
    }, () => {
        tabs.Move(1, 2);
    }, () => {
        tabs.Move(1, 0);
    }, () => {
        tabs.Close(2);
    }];
    changes.forEach(change => {
        act(change);
        Assert.ok(document.activeElement === close);
    });
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 3, 4], 4]);
    act(() => {
        tabs.Restore();
    });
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
    Assert.ok(screen.getByRole("tablist").lastElementChild?.contains(Plus()));
});