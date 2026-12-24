import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import { GoBack, Visit } from "../History/HistoryRules.ts";
import { ClosedTabMilliseconds, TabCommands } from "./TabCommands.ts";

/** Makes a window with the tabs 1, 2 and 3 whose time passes only when the test says so. */
function ThreeTabs(context: TestContext): TabCommands {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const tabs = new TabCommands();
    tabs.Add();
    tabs.Add();
    return tabs;
}

/** The numbers of the tabs that closed and can still come back. */
function ClosedIds(tabs: TabCommands): readonly number[] {
    return tabs.State.getState().ClosedIds;
}

/** The numbers of all tabs of the strip, in their order. */
function Ids(tabs: TabCommands): readonly number[] {
    return tabs.State.getState().Tabs.map(tab => tab.Id);
}

/** How often the action calls for the page of the selected tab. */
function PageCallsOf(tabs: TabCommands, act: () => void): number {
    const before = tabs.State.getState().PageCalls;
    act();
    return tabs.State.getState().PageCalls - before;
}

await test("each command that selects a tab calls for its page, also for that of the selected one", context => {
    const tabs = ThreeTabs(context);
    (["Add", "SelectNext", "SelectPrevious", "Close", "Restore", "OpenSettings"] as const).forEach(name => {
        Assert.equal(PageCallsOf(tabs, () => {
            tabs[name]();
        }), 1, name);
    });
    tabs.Select(1);
    Assert.equal(PageCallsOf(tabs, () => {
        tabs.Select(1);
        tabs.SelectAt(0);
    }), 2);
});

await test("a command in place, the close of another tab and a missing tab call for no page", context => {
    const tabs = ThreeTabs(context);
    Assert.equal(PageCallsOf(tabs, () => {
        tabs.Select(2, true);
        tabs.Close(2, true);
        tabs.Restore(2, true);
        tabs.Close(1);
        tabs.SelectAt(9);
        tabs.Move(3, 0);
    }), 0);
    Assert.deepEqual([tabs.State.getState().SelectedId, ClosedIds(tabs)], [2, [1]]);
});

await test("without a number the selected tab closes and the tab closed last comes back", context => {
    const tabs = ThreeTabs(context);
    tabs.Close(1);
    tabs.Close();
    Assert.deepEqual(ClosedIds(tabs), [1, 3]);
    tabs.Restore();
    Assert.deepEqual(ClosedIds(tabs), [1]);
    Assert.equal(tabs.State.getState().SelectedId, 3);
});

await test("bringing back a tab does nothing when none closed", context => {
    const tabs = ThreeTabs(context);
    const before = tabs.State.getState();
    tabs.Restore();
    Assert.equal(tabs.State.getState(), before);
});

await test("a closed tab can come back until its time is over", context => {
    const tabs = ThreeTabs(context);
    tabs.Close(2);
    context.mock.timers.tick(ClosedTabMilliseconds - 1);
    Assert.deepEqual(ClosedIds(tabs), [2]);
    context.mock.timers.tick(1);
    Assert.deepEqual(ClosedIds(tabs), []);
    Assert.deepEqual(Ids(tabs), [1, 3]);
});

await test("a tab that came back and closed again has its whole time anew", context => {
    const tabs = ThreeTabs(context);
    tabs.Close(2);
    context.mock.timers.tick(ClosedTabMilliseconds - 1);
    tabs.Restore(2);
    tabs.Close(2);
    context.mock.timers.tick(ClosedTabMilliseconds - 1);
    Assert.deepEqual(ClosedIds(tabs), [2]);
});

await test("each closed tab can come back for 30 seconds after its own close", context => {
    const tabs = ThreeTabs(context);
    tabs.Close(1);
    context.mock.timers.tick(10_000);
    tabs.Close(2);
    context.mock.timers.tick(19_999);
    Assert.deepEqual(ClosedIds(tabs), [1, 2]);
    context.mock.timers.tick(1);
    Assert.deepEqual(ClosedIds(tabs), [2]);
    context.mock.timers.tick(10_000);
    Assert.deepEqual(ClosedIds(tabs), []);
});

await test("a tab comes back as it was to its present place once an earlier closed tab is forgotten", context => {
    const tabs = ThreeTabs(context);
    tabs.OpenPage(2, "Settings");
    tabs.ChangeHistory(2, history => GoBack(Visit(history, { Text: "Second" })));
    const page = tabs.State.getState().Tabs[1]?.Page;
    tabs.Close(1);
    context.mock.timers.tick(10_000);
    tabs.Close(2);
    context.mock.timers.tick(20_000);
    Assert.deepEqual(ClosedIds(tabs), [2]);
    tabs.Restore();
    Assert.deepEqual(Ids(tabs), [2, 3]);
    Assert.equal(tabs.State.getState().SelectedId, 2);
    Assert.ok(page);
    Assert.deepEqual(tabs.State.getState().Tabs[0]?.Page, page);
});

await test("bringing back twice brings back the tab closed last and then the one closed before it", context => {
    const tabs = ThreeTabs(context);
    tabs.Close(1);
    tabs.Close(2);
    tabs.Restore();
    Assert.deepEqual([ClosedIds(tabs), tabs.State.getState().SelectedId], [[1], 2]);
    tabs.Restore();
    Assert.deepEqual([ClosedIds(tabs), tabs.State.getState().SelectedId], [[], 1]);
    Assert.deepEqual(Ids(tabs), [1, 2, 3]);
});