import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { Edge } from "../Docking/Edge.ts";
import { TestWindow } from "../Host/TestHost.ts";
import type { IPopUpRow } from "../PopUps/IPopUpRow.ts";
import type { TabCommands } from "../Tabs/TabCommands.ts";
import { NewThreeTabs } from "../Tabs/TestTabs.ts";
import { HintsOf, TabRows, WindowRows } from "./StripMenuRows.ts";

/** The names of the rows that move a tab. */
const _moveNames: readonly string[] = ["Move left", "Move right", "Move to start", "Move to end"];

/** The edges of the window, each with the name of the row that docks a tab there. */
const _edgeRows: readonly (readonly [Edge, string])[] =
    [["Left", "Dock left"], ["Right", "Dock right"], ["Top", "Dock top"], ["Bottom", "Dock bottom"]];

/** The names of the rows that dock a tab and bring it back. */
const _dockNames: readonly string[] = [..._edgeRows.map(([, name]) => name), "Undock"];

/** The names of the rows that close tabs. */
const _closeNames: readonly string[] = ["Close tab", "Close other tabs", "Close tabs to the right"];

/** Makes a window with the tabs 1, 2 and 3, of which 3 is selected and those of the numbers closed. */
function TabsWithout(context: TestContext, ...closed: readonly number[]): TabCommands {
    context.mock.timers.reset();
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const tabs = NewThreeTabs();
    closed.forEach(id => {
        tabs.Close(id);
    });
    return tabs;
}

/** The rows of the menu on the tab of the number, or on the plus without one. */
function RowsOn(tabs: TabCommands, id: number | null): readonly IPopUpRow[] {
    return TabRows(tabs, tabs.State.getState(), id, EnglishTexts, { Add: "add", Close: "close", Restore: "restore" });
}

/** The names of the rows. */
function Names(rows: readonly IPopUpRow[]): readonly unknown[] {
    return rows.map(row => row.Content);
}

/** The names of the rows with a line above them. */
function GroupStarts(rows: readonly IPopUpRow[]): readonly unknown[] {
    return Names(rows.filter(row => row.StartsGroup));
}

/** The names of the dimmed rows on the tab of the number. */
function Dimmed(tabs: TabCommands, id: number | null): readonly unknown[] {
    return Names(RowsOn(tabs, id).filter(row => row.IsDisabled));
}

/** Picks the row of the name on the tab of the number, and returns the open, the closed and the selected tabs. */
function AfterPick(tabs: TabCommands, id: number | null, name: string): readonly unknown[] {
    RowsOn(tabs, id).find(row => row.Content === name)?.OnPick();
    const { Tabs: all, ClosedIds: closed, SelectedId: selected } = tabs.State.getState();
    return [all.map(tab => tab.Id), closed, selected];
}

await test("a tab has the rows that open, move, dock and close, in groups without a line above the first", context => {
    const rows = RowsOn(TabsWithout(context), 2);
    Assert.deepEqual(Names(rows), ["New tab", ..._moveNames, ..._dockNames, ..._closeNames, "Reopen closed tab"]);
    Assert.deepEqual(GroupStarts(rows), ["Move left", "Dock left", "Close tab"]);
});

await test("the plus has the rows that open a tab, and an Undo item only the one that brings it back", context => {
    const tabs = TabsWithout(context, 1);
    Assert.deepEqual(Names(RowsOn(tabs, null)), ["New tab", "Reopen closed tab"]);
    Assert.deepEqual(Names(RowsOn(tabs, 1)), ["Reopen closed tab"]);
    [null, 1].forEach(id => {
        Assert.deepEqual([GroupStarts(RowsOn(tabs, id)), Dimmed(tabs, id)], [[], []]);
    });
    Assert.deepEqual(AfterPick(tabs, null, "New tab"), [[1, 2, 3, 4], [1], 4]);
});

await test("a row that can do nothing right now is dimmed", context => {
    const tabs = TabsWithout(context);
    Assert.deepEqual(Dimmed(tabs, 1), ["Move left", "Move to start", "Undock", "Reopen closed tab"]);
    Assert.deepEqual(Dimmed(tabs, 2), ["Undock", "Reopen closed tab"]);
    Assert.deepEqual(Dimmed(tabs, 3),
        ["Move right", "Move to end", "Undock", "Close tabs to the right", "Reopen closed tab"]);
    Assert.deepEqual(Dimmed(tabs, null), ["Reopen closed tab"]);
    Assert.deepEqual(Dimmed(TabsWithout(context, 1, 3), 2), ["Undock", "Close other tabs", "Close tabs to the right"]);
});

await test("the menu of a docked tab dims the row of its own edge, and offers the other edges and Undock", context => {
    const tabs = TabsWithout(context);
    _edgeRows.forEach(([edge, name]) => {
        tabs.Dock(2, edge);
        Assert.deepEqual(Dimmed(tabs, 2), [name, "Reopen closed tab"]);
    });
});

await test("each row acts on the tab of the menu", context => {
    const picks: readonly (readonly [string, readonly unknown[]])[] = [
        ["New tab", [[1, 2, 3, 4], [], 4]],
        ["Move left", [[2, 1, 3], [], 3]],
        ["Move right", [[1, 3, 2], [], 3]],
        ["Move to start", [[2, 1, 3], [], 3]],
        ["Move to end", [[1, 3, 2], [], 3]],
        ["Close tab", [[1, 2, 3], [2], 3]],
        ["Close other tabs", [[1, 2, 3], [1, 3], 2]],
        ["Close tabs to the right", [[1, 2, 3], [3], 2]],
    ];
    picks.forEach(([name, expected]) => {
        Assert.deepEqual(AfterPick(TabsWithout(context), 2, name), expected, name);
    });
});

await test("each row that closes tabs or brings one back leaves the window in place", context => {
    const picks: readonly (readonly [string, number | null, number])[] = [
        ["Close tab", 3, 2],
        ["Close other tabs", 2, 2],
        ["Close tabs to the right", 2, 2],
        ["Reopen closed tab", 1, 1],
        ["Reopen closed tab", null, 1],
    ];
    picks.forEach(([name, id, selected]) => {
        const tabs = TabsWithout(context, 1);
        const before = tabs.State.getState().PageCalls;
        Assert.equal(AfterPick(tabs, id, name).at(-1), selected, name);
        Assert.equal(tabs.State.getState().PageCalls, before, name);
    });
});

await test("an Undo item brings back its own tab, and the other places the one closed last", context => {
    Assert.deepEqual(AfterPick(TabsWithout(context, 1, 2), 1, "Reopen closed tab"), [[1, 2, 3], [2], 1]);
    [3, null].forEach(id => {
        Assert.deepEqual(AfterPick(TabsWithout(context, 1, 2), id, "Reopen closed tab"), [[1, 2, 3], [1], 2]);
    });
});

await test("the rows of the window do what its buttons do, and show only where the UI draws these", () => {
    const asked: string[] = [];
    const rows = WindowRows(TestWindow(asked), false, EnglishTexts);
    rows.forEach(row => {
        row.OnPick();
    });
    Assert.deepEqual(Names(rows), ["Minimize", "Maximize", "Close window"]);
    Assert.deepEqual(asked, ["Minimize", "ToggleMaximized", "Close"]);
    Assert.equal(WindowRows(TestWindow([]), true, EnglishTexts)[1]?.Content, "Restore");
    Assert.deepEqual([null, TestWindow([], { Buttons: "System" })].flatMap(
        frame => WindowRows(frame, false, EnglishTexts)), []);
});

await test("the shortcuts are written as the system does, and a browser shows none", () => {
    Assert.deepEqual(HintsOf(TestWindow([]), false, EnglishTexts),
        { Add: "Ctrl+T", Close: "Ctrl+W", Restore: "Ctrl+Shift+T" });
    Assert.deepEqual(HintsOf(TestWindow([]), true, EnglishTexts),
        { Add: "\u2318T", Close: "\u2318W", Restore: "\u21E7\u2318T" });
    Assert.deepEqual(HintsOf(null, false, EnglishTexts), {});
});

await test("the three rows whose keys act anywhere show them", context => {
    const hinted = RowsOn(TabsWithout(context), 2).filter(row => row.Hint !== undefined);
    Assert.deepEqual(Names(hinted), ["New tab", "Close tab", "Reopen closed tab"]);
    Assert.deepEqual(hinted.map(row => row.Hint), ["add", "close", "restore"]);
});