import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { PageArea } from "./PageArea.tsx";
import type { PageName } from "./PageName.ts";
import { NewServices } from "./TestServices.ts";

/** Draws the page area of a window with one tab for each of the pages, of which the last one is selected. */
function DrawPages(...pages: readonly PageName[]): TabCommands {
    const tabs = new TabCommands();
    pages.forEach((page, place) => {
        if (place > 0) {
            tabs.Add();
        }

        tabs.OpenPage(place + 1, page);
    });
    render(<PageArea Tabs={tabs} Services={NewServices()} Texts={EnglishTexts}
        ErrorLog={{ ReportError: Assert.fail }} />);
    return tabs;
}

/** The titles of the open panels of the page that shows. */
function Panels(): readonly (string | undefined)[] {
    return screen.queryAllByRole("region").filter(region => region.classList.contains("docked-panel"))
        .map(panel => panel.querySelector("h2")?.textContent);
}

/** Shows the tab at the place, counted from 0. */
function Select(tabs: TabCommands, place: number): void {
    act(() => {
        tabs.SelectAt(place);
    });
}

AddLayout();
afterEach(cleanup);

await test("each page has its panels, and the New Tab page has none", () => {
    const tabs = DrawPages("Settings", "RandomizerSettings", "RandomizerGenerate", "SpawnEditor", "NewTab");
    const panels = [0, 1, 2, 3, 4].map(place => {
        Select(tabs, place);
        return Panels();
    });
    Assert.deepEqual(panels,
        [["Categories"], ["Categories"], ["Generation status", "Results"], ["Spawn areas"], []]);
});

await test("a panel hides in its tab alone, and the page then opens like this in a new tab", async () => {
    const tabs = DrawPages("SpawnEditor", "Settings", "SpawnEditor");
    await userEvent.click(screen.getByRole("button", { name: "Hide Spawn areas" }));
    Assert.deepEqual(Panels(), []);
    Select(tabs, 0);
    Assert.deepEqual(Panels(), ["Spawn areas"]);
    Select(tabs, 1);
    Assert.deepEqual(Panels(), ["Categories"]);
    act(() => {
        tabs.Add();
        tabs.OpenPage(4, "SpawnEditor");
    });
    Assert.deepEqual(Panels(), []);
    Assert.ok(screen.getByRole("button", { name: "Spawn areas" }));
});