import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { Profiler, type ProfilerOnRenderCallback } from "react";
import { MiddleButton } from "../Shared/MouseButtons.ts";
import type { PointerPlace } from "../Shared/PointerPlace.ts";
import { FocusedBox } from "../Shared/TestFocus.ts";
import { RunOnMac } from "../Shared/TestSystem.ts";
import type { TabCommands } from "./TabCommands.ts";
import { TabDrag } from "./TabDrag.ts";
import { OpenTabs } from "./TabRules.ts";
import { TabStrip } from "./TabStrip.tsx";
import { EntrySize, LayOutEntries } from "./TestDragLayout.ts";
import { NewThreeTabs } from "./TestTabs.ts";

/** What tells the events of the pointer that drags in these tests, which jsdom lets an element capture. */
const _dragging: Readonly<Pick<PointerEventInit, "pointerId" | "isPrimary">> = { pointerId: 1, isPrimary: true };

/** What tells the press of a finger and its moves, whose button is -1. */
const _finger: Readonly<PointerEventInit> = { ..._dragging, pointerType: "touch", button: 0, buttons: 1 };

/** Draws the strip of a window with the tabs 1, 2 and 3, of which 3 is selected, and calls onDraw at each drawing. */
function DrawThreeTabs(onEmptySpacePress = mock.fn(), onDraw: ProfilerOnRenderCallback = mock.fn()): TabCommands {
    const tabs = NewThreeTabs();
    const texts = {
        NewTabPageName: "New Tab", CloseTabButtonName: "Close tab", NewTabButtonName: "New tab",
        TabListName: "Open tabs", UndoClosedTab: "Undo", SettingsPageName: "Settings",
    };
    render(<Profiler id="Strip" onRender={onDraw}>
        <TabStrip Tabs={tabs} GameFiles={null} Drag={new TabDrag(tabs)} Texts={texts}
            OnEmptySpacePress={onEmptySpacePress} onContextMenu={mock.fn()} />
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
    return [OpenTabs(state).map(tab => tab.Id), state.SelectedId];
}

/** The place of the tab with the keyboard focus, or -1 when no tab has it. */
function FocusedPlace(): number {
    return screen.getAllByRole("tab").findIndex(tab => tab === document.activeElement);
}

/** Presses the key on the control and tells whether the browser would still do what it does on it. */
function KeepsDefault(control: HTMLElement, press: KeyboardEventInit): boolean {
    return fireEvent.keyDown(control, press);
}

/** Sends the tab at the place an event of a pointer. */
function Send(type: "pointerDown" | "pointerMove" | "pointerUp" | "pointerCancel", place: number,
    details: PointerEventInit): void {
    fireEvent[type](TabAt(place), details);
}

/** The pointer on the entry at the place, at the fraction of its width. */
function Over(place: number, across: number): PointerPlace {
    const target = screen.getByRole("tablist").children[place];
    Assert.ok(target);
    return { target: target.querySelector("button") ?? target, coords: { clientX: (place + across) * EntrySize } };
}

/** The tab at the place, counted from 0, once it has the focus. */
function FocusedTab(place: number): HTMLElement {
    const tab = TabAt(place);
    tab.focus();
    return tab;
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
    ["close-tab-2", "undo-tab-2"].forEach(second => {
        Assert.equal(group.getAttribute("aria-owns"), `close-tab-1 ${second} close-tab-3 new-tab`);
        Assert.equal(Array.from(list.querySelectorAll("button:not([role=tab])"), button => button.id).join(" "),
            group.getAttribute("aria-owns"));
        act(() => {
            tabs.Close(2);
        });
    });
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
        const onEmptySpacePress = mock.fn();
        const tabs = DrawThreeTabs(onEmptySpacePress);
        await userEvent.pointer([
            { keys: "[MouseLeft]", target: CloseAt(0) }, { keys: "[MouseLeft]", target: below() },
        ]);
        Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
        Assert.equal(onEmptySpacePress.mock.callCount(), 0);
        act(() => {
            tabs.Restore();
        });
        cleanup();
    }
});

await test("a double click on the plus adds one tab and leaves what then lies under the pointer", async context => {
    const inPage = FocusedBox(context);
    LayOutEntries();

    for (const below of [() => screen.getByRole("tablist"), () => CloseAt(2), () => inPage]) {
        const onEmptySpacePress = mock.fn();
        const tabs = DrawThreeTabs(onEmptySpacePress);
        const onClick = mock.fn();
        inPage.addEventListener("click", onClick);
        await userEvent.pointer([{ keys: "[MouseLeft]", target: Plus() }, { keys: "[MouseLeft]", target: below() }]);
        Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3, 4], 4]);
        Assert.deepEqual([onEmptySpacePress.mock.callCount(), onClick.mock.callCount()], [0, 0]);
        cleanup();
    }
});

await test("a quick second click beside a tab that stays acts on its own", async () => {
    const onEmptySpacePress = mock.fn();
    const tabs = DrawThreeTabs(onEmptySpacePress);
    LayOutEntries();
    await userEvent.pointer([
        { keys: "[MouseLeft]", target: TabAt(1) }, { keys: "[MouseLeft]", target: screen.getByRole("tablist") },
    ]);
    Assert.equal(onEmptySpacePress.mock.callCount(), 1);
    await userEvent.pointer([
        { keys: "[MouseLeft]", target: TabAt(0) }, { keys: "[MouseLeft]", target: CloseAt(0) },
        { keys: "[MouseLeft]", target: CloseAt(1) },
    ]);
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 2]);
    act(() => {
        tabs.Restore();
    });
});

await test("a press from before the window lost the focus drops no click", async context => {
    const inPage = FocusedBox(context);
    const onClick = mock.fn();
    inPage.addEventListener("click", onClick);
    DrawThreeTabs();
    LayOutEntries();
    await userEvent.click(Plus());
    window.dispatchEvent(new FocusEvent("blur"));
    const second: MouseEventInit = { detail: 2 };
    fireEvent.mouseDown(inPage, second);
    fireEvent.click(inPage, second);
    Assert.equal(onClick.mock.callCount(), 1);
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
    Assert.ok(screen.queryByRole("button", { name: "Undo" }) === null);
    Assert.equal(screen.getAllByRole("tab").length, 2);
});

await test("a middle click closes a tab without selecting it, and the tab can come back", async () => {
    const tabs = DrawThreeTabs();
    await userEvent.pointer({ keys: "[MouseMiddle]", target: TabAt(0) });
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3], 3]);
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 1]);
});

await test("the release of a middle click is canceled when it closes a tab, so that Linux pastes nothing", () => {
    const tabs = DrawThreeTabs();
    const middleButton: MouseEventInit = { button: MiddleButton };
    fireEvent.mouseDown(TabAt(2), middleButton);
    Assert.equal(fireEvent.mouseUp(TabAt(2), middleButton), false);
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2], 2]);
    Assert.equal(fireEvent.mouseUp(TabAt(1), middleButton), true);
    act(() => {
        tabs.Restore();
    });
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

await test("the mouse on an entry leaves the window in place, and keys and the plus call for the page", async () => {
    const tabs = DrawThreeTabs();
    const before = tabs.State.getState().PageCalls;
    await userEvent.click(TabAt(0));
    await userEvent.click(CloseAt(0));
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    await userEvent.pointer({ keys: "[MouseMiddle]", target: TabAt(0) });
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 1]);
    Assert.equal(tabs.State.getState().PageCalls, before);
    await userEvent.click(Plus());
    Assert.equal(tabs.State.getState().PageCalls, before + 1);
    TabAt(0).focus();
    await userEvent.keyboard("{Enter}");
    Assert.equal(tabs.State.getState().PageCalls, before + 2);
    await userEvent.keyboard("{Delete}");
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 3, 4], 2]);
    Assert.equal(tabs.State.getState().PageCalls, before + 3);
    screen.getByRole("button", { name: "Undo" }).focus();
    await userEvent.keyboard("{Enter}");
    Assert.equal(tabs.State.getState().PageCalls, before + 4);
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

await test("Control with Left or Right moves the focused tab by one place up to the ends", async () => {
    const tabs = DrawThreeTabs();
    const moved = FocusedTab(0);
    const orders: string[] = [];

    for (const key of ["ArrowRight", "ArrowRight", "ArrowRight", "ArrowLeft"]) {
        await userEvent.keyboard(`{Control>}{${key}}{/Control}`);
        orders.push(tabs.State.getState().Tabs.map(tab => tab.Id).join(""));
        Assert.ok(document.activeElement === moved, key);
    }

    Assert.deepEqual(orders, ["213", "231", "231", "213"]);
    Assert.equal(tabs.State.getState().SelectedId, 3);
});

await test("the keys that move a tab are canceled, also at the end, and a screen reader tells them", () => {
    DrawThreeTabs();
    const press: KeyboardEventInit = { key: "ArrowLeft", code: "ArrowLeft", ctrlKey: true };
    Assert.equal(KeepsDefault(FocusedTab(0), press), false);
    Assert.equal(KeepsDefault(FocusedTab(0), { ...press, ctrlKey: false, metaKey: true }), true);
    Assert.equal(TabAt(0).getAttribute("aria-keyshortcuts"), "Control+ArrowLeft Control+ArrowRight");
});

await test("clicks on the selected tab and on another X, and a drag, leave the focus in the page", async context => {
    DrawThreeTabs();
    const box = FocusedBox(context);
    LayOutEntries();
    await userEvent.click(TabAt(2));
    Assert.ok(document.activeElement === box);
    await userEvent.pointer([{ keys: "[MouseLeft>]", ...Over(2, 0.5) }, Over(1, 0.25), "[/MouseLeft]"]);
    Assert.ok(document.activeElement === box);
    await userEvent.click(CloseAt(0));
    Assert.ok(document.activeElement === box);
    await userEvent.click(screen.getByRole("button", { name: "Undo" }));
});

await test("a press of the mouse takes the focus out of the strip, and one by assistive technology does not", () => {
    DrawThreeTabs();
    const focused = FocusedTab(2);
    const byTechnology: MouseEventInit = { detail: 0 };
    const byMouse: MouseEventInit = { detail: 1 };
    fireEvent.mouseDown(focused, byTechnology);
    Assert.ok(document.activeElement === focused);
    fireEvent.mouseDown(focused, byMouse);
    Assert.ok(document.activeElement === document.body);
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

await test("a press on the empty space or the app icon goes to the window, and one on a control does not", async () => {
    const onEmptySpacePress = mock.fn();
    const tabs = DrawThreeTabs(onEmptySpacePress);
    act(() => {
        tabs.Close(2);
    });
    const controls = [TabAt(0), Plus(), screen.getByRole("button", { name: "Undo" })];
    const counts: number[] = [];

    for (const target of [...controls, ...document.querySelectorAll(".tab-strip, .app-icon, .tab-list")]) {
        await userEvent.pointer({ keys: "[MouseRight][MouseLeft]", target });
        counts.push(onEmptySpacePress.mock.callCount());
    }

    Assert.deepEqual(counts, [0, 0, 0, 1, 2, 3]);
});

await test("a dragged tab moves with the button down, keeps its element and stays after the release", async () => {
    const tabs = DrawThreeTabs();
    const user = userEvent.setup();
    const dragged = TabAt(0);
    LayOutEntries();
    await user.pointer([{ keys: "[MouseLeft>]", ...Over(0, 0.5) }, Over(1, 0.75)]);
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
    Assert.ok(TabAt(1) === dragged);
    Assert.equal(dragged.parentElement?.style.transform, "translate(25px)");
    await user.pointer(["[/MouseLeft]", Over(2, 0.75)]);
    Assert.equal(dragged.parentElement.hasAttribute("style"), false);
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
});

await test("a press that arrives as a move of the pointer drags the tab too", async () => {
    const tabs = DrawThreeTabs();
    LayOutEntries();
    window.addEventListener("pointerdown", press => {
        const move: PointerEventInit = { ..._dragging, button: 0, buttons: 1, clientX: press.clientX };
        press.stopPropagation();
        fireEvent.pointerMove(TabAt(0), move);
    }, { capture: true, once: true });
    await userEvent.pointer([{ keys: "[MouseLeft>]", ...Over(0, 0.5) }, Over(1, 0.75)]);
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
});

await test("a press with Control held on a Mac neither selects a tab nor drags it", async context => {
    RunOnMac(context);
    const tabs = DrawThreeTabs();
    const user = userEvent.setup();
    LayOutEntries();
    await user.keyboard("{Control>}");
    await user.pointer([{ keys: "[MouseLeft>]", ...Over(0, 0.5) }, Over(1, 0.75), "[/MouseLeft]"]);
    Assert.deepEqual(OpenAndSelected(tabs), [[1, 2, 3], 3]);
});

await test("a drag goes on when the pressed tab loses the capture, and ends when the strip loses it", async () => {
    const tabs = DrawThreeTabs();
    const user = userEvent.setup();
    LayOutEntries();
    await user.pointer([{ keys: "[MouseLeft>]", ...Over(0, 0.5) }, Over(1, 0.25)]);
    fireEvent.lostPointerCapture(TabAt(0), _dragging);
    await user.pointer(Over(1, 0.75));
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
    fireEvent.lostPointerCapture(screen.getByRole("tablist"), _dragging);
    await user.pointer(Over(2, 0.75));
    Assert.deepEqual(OpenAndSelected(tabs), [[2, 1, 3], 1]);
});

await test("a cancel, a lost capture and a window that loses the focus lay the dragged tab in its place", async () => {
    LayOutEntries();

    for (const end of ["pointerCancel", "lostPointerCapture", "blur"] as const) {
        DrawThreeTabs();
        await userEvent.pointer([{ keys: "[MouseLeft>]", ...Over(0, 0.5) }, Over(1, 0.25)]);
        const entry = TabAt(0).parentElement;
        Assert.equal(entry?.style.transform, "translate(75px)");
        fireEvent[end](end === "blur" ? window : screen.getByRole("tablist"), _dragging);
        Assert.equal(entry.hasAttribute("style"), false);
        cleanup();
    }
});

await test("a press becomes a drag 5 pixels away, and stays one when the pointer comes back", async () => {
    DrawThreeTabs();
    const user = userEvent.setup();
    const entry = TabAt(0).parentElement;
    LayOutEntries();
    await user.pointer({ keys: "[MouseLeft>]", ...Over(0, 0.5) });

    for (const [clientX, shown] of [[54, ""], [55, "translate(5px)"], [52, "translate(2px)"]] as const) {
        await user.pointer({ target: TabAt(0), coords: { clientX } });
        Assert.equal(entry?.style.transform, shown);
    }

    await user.pointer("[/MouseLeft]");
});

await test("a finger that the browser takes over to scroll leaves the tab in its place before the drag", () => {
    const tabs = DrawThreeTabs();
    LayOutEntries();
    Send("pointerDown", 2, { ..._finger, clientX: 250 });
    Send("pointerMove", 2, { ..._finger, button: -1, clientX: 20 });
    Assert.deepEqual(OpenAndSelected(tabs)[0], [3, 1, 2]);
    Send("pointerCancel", 0, _finger);
    Assert.deepEqual(OpenAndSelected(tabs)[0], [1, 2, 3]);
    Assert.ok(screen.getByRole("tablist").querySelector("[style]") === null);
});

await test("a mouse and a second finger neither move nor drop the tab that a finger drags", () => {
    const tabs = DrawThreeTabs();
    const others: readonly PointerEventInit[] = [
        { pointerId: 2, isPrimary: true, pointerType: "mouse" }, { ..._finger, pointerId: 3, isPrimary: false },
    ];
    LayOutEntries();
    Send("pointerDown", 0, { ..._finger, clientX: 50 });
    Send("pointerMove", 0, { ..._finger, button: -1, clientX: 175 });
    const dragged = TabAt(1).parentElement;
    Assert.equal(dragged?.style.transform, "translate(25px)");
    others.forEach(other => {
        Send("pointerMove", 2, { ...other, button: -1, buttons: 0, clientX: 280 });
        Send("pointerDown", 2, { ...other, button: 0, buttons: 1, clientX: 280 });
        Send("pointerMove", 2, { ...other, button: -1, buttons: 1, clientX: 10 });
        Send("pointerUp", 2, { ...other, button: 0, buttons: 0, clientX: 10 });
        Assert.deepEqual(OpenAndSelected(tabs)[0], [2, 1, 3]);
        Assert.equal(dragged.style.transform, "translate(25px)");
    });
    Send("pointerMove", 1, { ..._finger, button: -1, clientX: 275 });
    Assert.deepEqual(OpenAndSelected(tabs)[0], [2, 3, 1]);
    Send("pointerUp", 2, { ..._finger, buttons: 0, clientX: 275 });
    Assert.equal(dragged.hasAttribute("style"), false);
    Assert.deepEqual(OpenAndSelected(tabs)[0], [2, 3, 1]);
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
    Assert.ok(screen.getByRole("tablist").querySelector("[style]") === null);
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