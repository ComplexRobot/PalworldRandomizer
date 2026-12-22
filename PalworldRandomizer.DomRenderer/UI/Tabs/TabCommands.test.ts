import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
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
    Assert.deepEqual(tabs.State.getState().Tabs.map(tab => tab.Id), [1, 3]);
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