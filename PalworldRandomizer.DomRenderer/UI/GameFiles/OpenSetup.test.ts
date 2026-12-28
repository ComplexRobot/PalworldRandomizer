import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IHistory } from "../History/IHistory.ts";
import { CurrentCategory, OpenCategory } from "../Settings/CategoryRules.ts";
import { SettingsCategories } from "../Settings/SettingsCategory.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { OpenSetup } from "./OpenSetup.ts";

/** The history of the page in the selected tab. */
function SelectedHistory(tabs: TabCommands): IHistory {
    const { Tabs: all, SelectedId: id } = tabs.State.getState();
    const selected = all.find(tab => tab.Id === id);
    Assert.ok(selected);
    return selected.Page.History;
}

await test("Setup stays as it is in the selected tab, and comes in the place of another category", () => {
    const tabs = new TabCommands();
    tabs.OpenSettings();
    const shown = tabs.State.getState();
    OpenSetup(tabs);
    Assert.ok(tabs.State.getState() === shown);
    tabs.ChangeHistory(shown.SelectedId, OpenCategory("Licenses"));
    OpenSetup(tabs);
    Assert.equal(CurrentCategory(SettingsCategories, SelectedHistory(tabs)), "Setup");
    Assert.equal(tabs.State.getState().SelectedId, shown.SelectedId);
});