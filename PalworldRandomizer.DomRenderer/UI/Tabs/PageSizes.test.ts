import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Arrangement } from "../Docking/Arrangement.ts";
import { PartPlace } from "../Docking/PartPlaces.ts";
import { Column, Part, Row } from "../Docking/TestArrangements.ts";
import { OpenArrangement } from "./DockedTabs.ts";
import type { TabCommands } from "./TabCommands.ts";
import { NewThreeTabs } from "./TestTabs.ts";

/** The sizes that a test gives the tab 1 at the left edge and the middle. */
const _sizes: Arrangement = Row(1, Part("Tab 1", 0.6), Part("Middle", 0.4));

/** The widths of the parts of the names, in percent of the page area. */
function Widths(tabs: TabCommands, ...names: readonly string[]): readonly number[] {
    const arrangement = OpenArrangement(tabs.State.getState());
    return names.map(name => Math.round(100 * PartPlace(arrangement, name).Place.Width.Share));
}

/** Gives the pages that show the sizes of the arrangement. */
function SetSizes(tabs: TabCommands, sizes: Arrangement): void {
    tabs.ChangePageSizes(() => sizes);
}

await test("the change gets the arrangement of the pages that show, and the others stay as they were", () => {
    const tabs = NewThreeTabs();
    tabs.Dock(1, "Left");
    const before = tabs.State.getState();
    const seen: Arrangement[] = [];
    tabs.ChangePageSizes(arrangement => {
        seen.push(arrangement);
        return _sizes;
    });
    Assert.deepEqual(seen, [OpenArrangement(before)]);
    Assert.deepEqual(Widths(tabs, "Tab 1", "Middle"), [60, 40]);
    Assert.deepEqual({ ...tabs.State.getState(), Arrangement: before.Arrangement }, before);
});

await test("a page keeps its size while the user selects other tabs", () => {
    const tabs = NewThreeTabs();
    tabs.Dock(1, "Left");
    SetSizes(tabs, _sizes);
    [1, 2, 3].forEach(id => {
        tabs.Select(id);
    });
    tabs.Add();
    Assert.deepEqual(Widths(tabs, "Tab 1", "Middle"), [60, 40]);
});

await test("a docked tab comes back to its place and size after another border moved", context => {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const tabs = NewThreeTabs();
    tabs.Dock(1, "Left");
    tabs.Dock(2, "Right");
    SetSizes(tabs, Row(1, Part("Tab 1", 0.25), Part("Middle", 0.35), Part("Tab 2", 0.4)));
    tabs.Close(1);
    Assert.deepEqual(Widths(tabs, "Middle", "Tab 2"), [47, 53]);
    SetSizes(tabs, Row(1, Part("Middle", 0.8), Part("Tab 2", 0.2)));
    Assert.deepEqual(Widths(tabs, "Middle", "Tab 2"), [80, 20]);
    tabs.Restore(1);
    Assert.deepEqual(Widths(tabs, "Tab 1", "Middle", "Tab 2"), [25, 60, 15]);
});

await test("the size of a page in a column between others survives JSON", () => {
    const tabs = NewThreeTabs();
    tabs.Dock(1, "Left");
    tabs.Dock(2, "Top");
    const sizes = Column(1, Part("Tab 2", 0.25), Row(0.75, Part("Tab 1", 0.5), Part("Middle", 0.5)));
    SetSizes(tabs, sizes);
    Assert.deepEqual(JSON.parse(JSON.stringify(tabs.State.getState().Arrangement)), sizes);
});