import Assert from "node:assert/strict";
import { test } from "node:test";
import { SetHidden } from "../Docking/ArrangementRules.ts";
import { GoBack, Visit } from "../History/HistoryRules.ts";
import { FirstArrangement } from "../Pages/PageArrangement.ts";
import type { ITabState } from "./ITabState.ts";
import type { TabChange } from "./TabChange.ts";
import {
    AddTab, ChangeArrangement, ChangeHistory, CloseTab, FirstTab, ForgetTab, IdsAfter, MoveTab, MoveTabBy, OpenPage,
    OtherIds, RestoreTab, SearchIn, SelectNextTab, SelectPreviousTab, SelectTab, SelectTabAt, TabNear, TabsByAge,
} from "./TabRules.ts";

/** The change that applies the rule to the tab of the number or at the place. */
function On(rule: (state: ITabState, tab: number) => ITabState, tab: number): TabChange {
    return state => rule(state, tab);
}

/** The state after the changes, one after the other, of a window with the tabs 1, 2 and 3, of which 3 is selected. */
function After(...changes: readonly TabChange[]): ITabState {
    return [AddTab, AddTab, ...changes].reduce((state, change) => change(state), FirstTab());
}

/** The numbers of the tabs in the strip's order, with closed ones in parentheses and a star at the selected one. */
function Strip(state: ITabState): string {
    return state.Tabs.map(({ Id: id }) => {
        const text = state.ClosedIds.includes(id) ? `(${String(id)})` : String(id);
        return id === state.SelectedId ? `${text}*` : text;
    }).join(" ");
}

/** The names of the pages of the tabs, in the strip's order. */
function PageNames(state: ITabState): readonly string[] {
    return state.Tabs.map(tab => tab.Page.Name);
}

/** Hides the panel of the Spawn Editor in the tab of the number. */
function HidePanel(state: ITabState, tab: number): ITabState {
    return ChangeArrangement(state, tab, arrangement => SetHidden(arrangement, "SpawnAreas", true));
}

await test("a new window holds one selected tab with an empty search box", () => {
    Assert.equal(Strip(FirstTab()), "1*");
    Assert.deepEqual(FirstTab().Tabs.map(tab => tab.SearchText), [""]);
});

await test("a new tab goes after the others and is selected", () => {
    Assert.equal(Strip(After(On(SelectTab, 1), AddTab)), "1 2 3 4*");
});

await test("a new tab goes after a closed one at the end of the strip and shows the New Tab page", () => {
    const state = After(before => OpenPage(before, 3, "Settings"), On(CloseTab, 3), AddTab);
    Assert.equal(Strip(state), "1 2 (3) 4*");
    Assert.deepEqual(PageNames(state), ["NewTab", "NewTab", "Settings", "NewTab"]);
});

await test("a tab is selected by its number and by its place among the open tabs", () => {
    Assert.equal(Strip(After(On(SelectTab, 2))), "1 2* 3");
    Assert.equal(Strip(After(On(CloseTab, 1), On(SelectTabAt, 0))), "(1) 2* 3");
});

await test("a place past the last tab and the number of a closed tab select nothing", () => {
    Assert.equal(Strip(After(On(SelectTabAt, 3))), "1 2 3*");
    Assert.equal(Strip(After(On(CloseTab, 1), On(SelectTab, 1))), "(1) 2 3*");
});

await test("the next and the previous tab go round the ends and pass by closed tabs", () => {
    Assert.equal(Strip(After(SelectNextTab)), "1* 2 3");
    Assert.equal(Strip(After(On(SelectTab, 1), SelectPreviousTab)), "1 2 3*");
    Assert.equal(Strip(After(On(SelectTab, 1), On(CloseTab, 2), SelectNextTab)), "1 (2) 3*");
    Assert.equal(Strip(After(On(CloseTab, 2), SelectPreviousTab)), "1* (2) 3");
});

await test("closing the selected tab selects the next one, else the one before it", () => {
    Assert.equal(Strip(After(On(SelectTab, 2), On(CloseTab, 2))), "1 (2) 3*");
    Assert.equal(Strip(After(On(CloseTab, 3))), "1 2* (3)");
});

await test("closing the only open tab adds a tab with the New Tab page right after it", () => {
    const state = After(before => OpenPage(before, 2, "Settings"), On(CloseTab, 1), On(CloseTab, 3), On(CloseTab, 2));
    Assert.equal(Strip(state), "(1) (2) 4* (3)");
    Assert.deepEqual(PageNames(state), ["NewTab", "Settings", "NewTab", "NewTab"]);
});

await test("closing another tab keeps the selected one, and a closed tab does not close again", () => {
    Assert.equal(Strip(After(On(CloseTab, 1))), "(1) 2 3*");
    Assert.deepEqual(After(On(CloseTab, 1), On(CloseTab, 1)).ClosedIds, [1]);
});

await test("the other tabs and those to the right of a tab are the open ones in the order of the strip", () => {
    const state = After(AddTab, On(CloseTab, 1), On(CloseTab, 3));
    Assert.equal(Strip(state), "(1) 2 (3) 4*");
    Assert.deepEqual([OtherIds(state, 4), IdsAfter(state, 2), IdsAfter(state, 4)], [[2], [4], []]);
});

await test("a closed tab comes back to its place with its search text, selected", () => {
    const state = After(before => SearchIn(before, 2, "pal"), On(CloseTab, 2), On(RestoreTab, 2));
    Assert.equal(Strip(state), "1 2* 3");
    Assert.deepEqual(state.Tabs.map(tab => tab.SearchText), ["", "pal", ""]);
});

await test("a page opens in its tab alone, in its place, with a new history", () => {
    const state = After(before => ChangeHistory(before, 2, history => Visit(history, { Text: "Second" })),
        before => OpenPage(before, 2, "SpawnEditor"));
    Assert.equal(Strip(state), "1 2 3*");
    Assert.deepEqual(PageNames(state), ["NewTab", "SpawnEditor", "NewTab"]);
    Assert.deepEqual(state.Tabs[1]?.Page.History.Behind, []);
});

await test("an arrangement changes in its tab alone, and its page then opens with it in any tab", () => {
    const first = FirstArrangement("SpawnEditor");
    const hidden = SetHidden(first, "SpawnAreas", true);
    const state = After(before => OpenPage(before, 1, "SpawnEditor"), before => OpenPage(before, 2, "SpawnEditor"),
        On(HidePanel, 1), before => OpenPage(before, 3, "SpawnEditor"));
    Assert.deepEqual(state.Tabs.map(tab => tab.Page.Arrangement), [hidden, first, hidden]);
    Assert.deepEqual(OpenPage(state, 3, "Settings").Tabs[2]?.Page.Arrangement, FirstArrangement("Settings"));
});

await test("a page opens without the passing changes of a drag that goes on", () => {
    const first = FirstArrangement("SpawnEditor");
    const hidden = SetHidden(first, "SpawnAreas", true);
    const state = After(before => OpenPage(before, 1, "SpawnEditor"),
        before => ChangeArrangement(before, 1, () => hidden, true), before => OpenPage(before, 2, "SpawnEditor"),
        before => ChangeArrangement(before, 1, present => present), before => OpenPage(before, 3, "SpawnEditor"));
    Assert.deepEqual(state.Tabs.map(tab => tab.Page.Arrangement), [hidden, first, hidden]);
});

await test("an arrangement stays while the user goes back in the page, and a missing tab changes nothing", () => {
    const state = After(before => OpenPage(before, 2, "SpawnEditor"), On(HidePanel, 2));
    const back = ChangeHistory(state, 2, history => GoBack(Visit(history, { Text: "Second" })));
    Assert.deepEqual(back.Tabs[1]?.Page.Arrangement, state.Tabs[1]?.Page.Arrangement);
    Assert.equal(HidePanel(state, 9), state);
});

await test("a closed tab comes back with its page and its place in the history", () => {
    const open = After(before => OpenPage(before, 2, "Settings"),
        before => ChangeHistory(before, 2, history => GoBack(Visit(history, { Text: "Second" }))));
    const state = RestoreTab(CloseTab(open, 2), 2);
    Assert.equal(state.Tabs[1]?.Page.Name, "Settings");
    Assert.deepEqual(state.Tabs[1].Page, open.Tabs[1]?.Page);
    Assert.deepEqual(state.Tabs[1].Page.History.Ahead, [{ Text: "Second" }]);
});

await test("a forgotten tab does not come back, and an open tab is neither forgotten nor restored", () => {
    Assert.equal(Strip(After(On(CloseTab, 2), On(ForgetTab, 2), On(RestoreTab, 2))), "1 3*");
    Assert.equal(Strip(After(On(ForgetTab, 2), On(RestoreTab, 2))), "1 2 3*");
});

await test("a tab moves to a place among the tabs and the closed ones, and the selection stays", () => {
    Assert.equal(Strip(After(state => MoveTab(state, 1, 1))), "2 1 3*");
    Assert.equal(Strip(After(On(CloseTab, 1), state => MoveTab(state, 3, 0))), "3* (1) 2");
    Assert.equal(Strip(After(state => MoveTab(state, 1, 2))), "2 3* 1");
});

await test("a missing tab does not move", () => {
    Assert.equal(Strip(After(state => MoveTab(state, 4, 0))), "1 2 3*");
});

await test("a tab moves by places over the closed ones and stops at the ends, and a missing one does not move", () => {
    const state = After(On(CloseTab, 2));
    Assert.equal(Strip(MoveTabBy(state, 1, 1)), "(2) 1 3*");
    Assert.equal(Strip(MoveTabBy(state, 3, -1)), "1 3* (2)");
    Assert.equal(MoveTabBy(state, 1, -1), state);
    Assert.equal(MoveTabBy(state, 3, 1), state);
    Assert.equal(MoveTabBy(state, 9, 1), state);
});

await test("the tab near a place is the next open one, else the last one before it", () => {
    const state = After(On(CloseTab, 1), On(CloseTab, 3));
    Assert.deepEqual([0, 1, 2].map(place => TabNear(state, place)?.Id), [2, 2, 2]);
    Assert.deepEqual([0, 1, 2, 3].map(place => TabNear(After(), place)?.Id), [1, 2, 3, 3]);
});

await test("the tabs keep their order by age while one moves", () => {
    Assert.deepEqual(TabsByAge(MoveTab(After(), 3, 0)).map(tab => tab.Id), [1, 2, 3]);
});