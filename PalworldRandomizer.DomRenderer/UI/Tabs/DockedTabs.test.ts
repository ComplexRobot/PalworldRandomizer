import Assert from "node:assert/strict";
import { test } from "node:test";
import { PartNames } from "../Docking/ArrangementRules.ts";
import type { Edge } from "../Docking/Edge.ts";
import { Part, Row } from "../Docking/TestArrangements.ts";
import { DockedEdge, MiddleAlone, MiddleTabId, OpenArrangement, ShownPart } from "./DockedTabs.ts";
import { DockTab, UndockTab } from "./DockRules.ts";
import { DropPlace } from "./DropPlace.ts";
import type { ITabState } from "./ITabState.ts";
import type { TabChange } from "./TabChange.ts";
import { CloseTab, ForgetTab, RestoreTab, SelectTab } from "./TabRules.ts";
import { NewThreeTabs } from "./TestTabs.ts";

/** The share of the page area that a tab takes when it docks. */
const _third = 1 / 3;

/** The change that applies the rule to the tab of the number. */
function On(rule: (state: ITabState, id: number) => ITabState, id: number): TabChange {
    return state => rule(state, id);
}

/** The change that docks the tab of the number at the edge. */
function Dock(id: number, edge: Edge): TabChange {
    return state => DockTab(state, id, edge);
}

/** The state after the changes, one after the other, of a window with the tabs 1, 2 and 3, of which 3 is selected. */
function After(...changes: readonly TabChange[]): ITabState {
    return changes.reduce((state, change) => change(state), NewThreeTabs().State.getState());
}

/** The names of the parts that show, from the left to the right and from the top to the bottom. */
function ShownParts(state: ITabState): readonly string[] {
    return PartNames(OpenArrangement(state));
}

/** The numbers of all tabs in the order of the strip, that of the tab in the middle and that of the selected one. */
function StripMiddleSelected(state: ITabState): readonly unknown[] {
    return [state.Tabs.map(tab => tab.Id), MiddleTabId(state), state.SelectedId];
}

await test("a docked tab takes a third at its edge, and the selected tab stays in the middle", () => {
    const orders: readonly (readonly [Edge, readonly string[]])[] = [
        ["Left", ["Tab 1", "Middle"]], ["Right", ["Middle", "Tab 1"]],
        ["Top", ["Tab 1", "Middle"]], ["Bottom", ["Middle", "Tab 1"]],
    ];
    orders.forEach(([edge, parts]) => {
        const state = After(Dock(1, edge));
        Assert.deepEqual(ShownParts(state), parts, edge);
        Assert.equal(DockedEdge(state, 1), edge);
        Assert.deepEqual(StripMiddleSelected(state), [[1, 2, 3], 3, 3], edge);
        Assert.deepEqual([1, 2, 3].map(id => ShownPart(state, id)), ["Tab 1", null, "Middle"], edge);
    });
    Assert.deepEqual(After(Dock(1, "Left")).Arrangement, Row(1, Part("Tab 1", _third), Part("Middle", 1 - _third)));
});

await test("the tab docked last stands at the edge itself, outside the tabs docked before", () => {
    Assert.deepEqual(ShownParts(After(Dock(1, "Left"), Dock(2, "Left"))), ["Tab 2", "Tab 1", "Middle"]);
    const state = After(Dock(1, "Left"), Dock(2, "Top"));
    Assert.equal(state.Arrangement.Kind, "Column");
    Assert.deepEqual([1, 2, 3].map(id => DockedEdge(state, id)), ["Left", "Top", null]);
});

await test("a docked tab docks at another edge as if it came from the middle", () => {
    Assert.deepEqual(After(Dock(1, "Left"), Dock(1, "Bottom")), After(Dock(1, "Bottom")));
});

await test("the middle shows the undocked tab selected last, while a docked tab stays selected", () => {
    const state = After(On(SelectTab, 1), On(SelectTab, 3), Dock(3, "Top"));
    Assert.deepEqual(StripMiddleSelected(state), [[1, 2, 3], 1, 3]);
});

await test("a new tab opens in the middle once the user docks or closes the last undocked one", () => {
    const twoDocked = [Dock(1, "Left"), Dock(2, "Right")];
    Assert.deepEqual(StripMiddleSelected(After(...twoDocked, Dock(3, "Top"))), [[1, 2, 3, 4], 4, 3]);
    Assert.deepEqual(StripMiddleSelected(After(...twoDocked, On(CloseTab, 3))), [[1, 2, 3, 4], 4, 4]);
    Assert.deepEqual(StripMiddleSelected(After(...twoDocked, On(SelectTab, 1), On(CloseTab, 3))),
        [[1, 2, 3, 4], 4, 1]);
});

await test("after a selected docked tab closes, the tab in the middle is selected and has the whole area", () => {
    const state = After(On(SelectTab, 1), Dock(1, "Left"), On(CloseTab, 1));
    Assert.deepEqual(StripMiddleSelected(state), [[1, 2, 3], 3, 3]);
    Assert.deepEqual(OpenArrangement(state), MiddleAlone());
    Assert.equal(ShownPart(state, 1), null);
});

await test("a closed docked tab comes back to its place and size, and a forgotten one leaves nothing", () => {
    const docked = [Dock(1, "Left"), Dock(2, "Top")];
    const restored = After(...docked, On(CloseTab, 1), On(RestoreTab, 1));
    Assert.deepEqual(OpenArrangement(restored), After(...docked).Arrangement);
    Assert.equal(restored.SelectedId, 1);
    Assert.deepEqual(After(Dock(1, "Left"), On(CloseTab, 1), On(ForgetTab, 1)).Arrangement, MiddleAlone());
});

await test("a dragged tab shows and gets a third at each edge while closed docked tabs can still come back", () => {
    const before = After(Dock(1, "Left"), On(CloseTab, 1), Dock(2, "Right"), On(CloseTab, 2));
    const sizes = (["Left", "Right", "Top", "Bottom"] as const).map(edge => {
        const { Width: width, Height: height } = DropPlace(before, { TabId: 3, Spot: edge }, null);
        return [width, height].map(length => Math.round(100 * length.Share));
    });
    Assert.deepEqual(sizes, [[33, 100], [33, 100], [100, 33], [100, 33]]);
    Assert.deepEqual([1, 2].map(id => DockedEdge(DockTab(before, 3, "Top"), id)), ["Left", "Right"]);
});

await test("a tab that comes back to the middle shows there and is selected, also beside another docked tab", () => {
    const alone = After(Dock(1, "Left"), On(UndockTab, 1));
    Assert.deepEqual(StripMiddleSelected(alone), [[1, 2, 3], 1, 1]);
    Assert.deepEqual(alone.Arrangement, MiddleAlone());
    const beside = After(Dock(1, "Left"), Dock(2, "Left"), On(SelectTab, 2), On(UndockTab, 1));
    Assert.deepEqual(StripMiddleSelected(beside), [[1, 2, 3], 1, 1]);
    Assert.deepEqual(ShownParts(beside), ["Tab 2", "Middle"]);
});

await test("a closed or missing tab does not dock, and a closed or undocked one does not come back", () => {
    const state = After(Dock(1, "Left"), On(CloseTab, 1));
    [Dock(1, "Top"), Dock(9, "Top"), On(UndockTab, 1), On(UndockTab, 2)].forEach((change, place) => {
        Assert.ok(change(state) === state, `change ${String(place + 1)}`);
    });
});

await test("the places and sizes of the docked tabs survive JSON", () => {
    const { Arrangement: arrangement } = After(Dock(1, "Left"), Dock(2, "Top"));
    Assert.deepEqual(JSON.parse(JSON.stringify(arrangement)), arrangement);
});

await test("the commands that dock, use and undock a tab leave the window in place", () => {
    const tabs = NewThreeTabs();
    const { PageCalls: before } = tabs.State.getState();
    tabs.Dock(1, "Left");
    tabs.Use(1);
    Assert.equal(tabs.State.getState().SelectedId, 1);
    tabs.Use(3);
    tabs.Undock(1);
    const after = tabs.State.getState();
    Assert.deepEqual([after.SelectedId, after.PageCalls], [1, before]);
});