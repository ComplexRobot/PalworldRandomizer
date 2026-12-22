import Assert from "node:assert/strict";
import { test } from "node:test";
import type { ITabState } from "./ITabState.ts";
import { OpenSettings } from "./OpenSettings.ts";
import { AddTab, CloseTab, FirstTab, OpenPage, SelectTab } from "./TabRules.ts";

/** The number and the page of each tab that did not close, with a star after the selected one. */
function Strip(state: ITabState): string {
    return state.Tabs.filter(tab => !state.ClosedIds.includes(tab.Id))
        .map(tab => `${String(tab.Id)} ${tab.Page.Name}${tab.Id === state.SelectedId ? "*" : ""}`).join(", ");
}

/** The tabs 1 and 2 with the New Tab page, of which 2 is selected. */
function TwoTabs(): ITabState {
    return AddTab(FirstTab());
}

await test("the Settings page opens in a tab after the others, and then its tab is selected again", () => {
    const opened = OpenSettings(SelectTab(TwoTabs(), 1));
    Assert.equal(Strip(opened), "1 NewTab, 2 NewTab, 3 Settings*");
    Assert.equal(Strip(OpenSettings(AddTab(opened))), "1 NewTab, 2 NewTab, 3 Settings*, 4 NewTab");
});

await test("the first of several tabs that show the Settings page is selected, however it came to show it", () => {
    const opened = OpenPage(OpenSettings(TwoTabs()), 1, "Settings");
    Assert.equal(Strip(OpenSettings(opened)), "1 Settings*, 2 NewTab, 3 Settings");
});

await test("a closed tab with the Settings page does not count as open", () => {
    Assert.equal(Strip(OpenSettings(CloseTab(OpenSettings(TwoTabs()), 3))), "1 NewTab, 2 NewTab, 4 Settings*");
});