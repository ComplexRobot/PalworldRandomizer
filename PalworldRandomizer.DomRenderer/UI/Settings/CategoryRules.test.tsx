import Assert from "node:assert/strict";
import { test } from "node:test";
import { GoBack, NewHistory, Visit } from "../History/HistoryRules.ts";
import type { IHistory } from "../History/IHistory.ts";
import { AppPages } from "../Pages/AppPage.ts";
import { CurrentCategory, FirstEntry, OpenCategory } from "./CategoryRules.ts";
import { SettingsCategories, type SettingsCategory } from "./SettingsCategory.ts";

/** The history of a Settings page that opens. */
function SettingsHistory(): IHistory {
    return NewHistory(FirstEntry("Settings"));
}

/** The category that a Settings page with the history shows. */
function ShownCategory(history: IHistory): SettingsCategory {
    return CurrentCategory(SettingsCategories, history);
}

await test("each page with categories opens with its first one, and no other page has a category", () => {
    Assert.deepEqual(AppPages.map(page => FirstEntry(page).Category),
        ["AreaSelections", undefined, undefined, "Setup"]);
});

await test("each opened category is an entry of the history, and back shows the one before", () => {
    const licenses = OpenCategory("Licenses")(SettingsHistory());
    Assert.equal(ShownCategory(licenses), "Licenses");
    const again = OpenCategory("Setup")(licenses);
    const shown = [again, GoBack(again), GoBack(GoBack(again))].map(ShownCategory);
    Assert.deepEqual(shown, ["Setup", "Licenses", "Setup"]);
});

await test("the category that shows opens again as another object and without a new entry", () => {
    const before = OpenCategory("Licenses")(SettingsHistory());
    const after = OpenCategory("Licenses")(before);
    Assert.deepEqual(after, before);
    Assert.notEqual(after.Current, before.Current);
});

await test("an entry of the Settings page without a category shows the first one", () => {
    Assert.equal(ShownCategory(Visit(SettingsHistory(), { Text: "Second" })), "Setup");
});