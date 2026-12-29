import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { CategoryButton, DrawPage } from "../Pages/TestCategories.tsx";
import { NewServices } from "../Pages/TestServices.ts";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { Click } from "../Shared/TestClicks.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import { FilteredGame } from "./TestFilteredGame.ts";
import {
    ActiveFilters, ClickFilters, ClickReverse, ClickValue, FiltersButton, OpenedGroups, OrderBox, StarredTitles,
} from "./TestMemberPage.tsx";
import { NewRandomizer } from "./TestRandomizerStore.ts";

/** What the page shows of the search, the order, the filters and the groups. */
function Layout(): readonly unknown[] {
    return [
        screen.getByRole<HTMLInputElement>("searchbox").value,
        OrderBox().value,
        screen.getByRole("checkbox", { name: "Reverse the order" }).getAttribute("aria-checked"),
        ActiveFilters(),
        FiltersButton().getAttribute("aria-expanded"),
        OpenedGroups(),
        StarredTitles(),
    ];
}

AddLayout();
AddPopovers();
AddVisibility();
afterEach(cleanup);

await test("each list keeps its layout while another category, another page or another tab shows", async () => {
    const randomizer = NewRandomizer();
    randomizer.UseGameLists(FilteredGame);
    const { Tabs: tabs } = DrawPage("RandomizerSettings", NewServices({ Randomizer: randomizer }));
    const firstAreas = Layout();
    await userEvent.click(CategoryButton("Possible Pal Spawns"));
    await Click("Alpha Pals");
    await ClickFilters();
    await ClickReverse();
    await ClickValue("Fire");
    await ClickValue("Ghost");
    await ClickValue("Ghost");
    await Click("Pals");
    await userEvent.type(screen.getByRole("searchbox"), "Pal");
    await Click("Pals");
    const characters = Layout();
    Assert.deepEqual(characters.slice(0, -1), ["Pal", "Palpedia", "true",
        ["Showing Fire", "Hiding Ghost"], "true", ["Alpha Pals"]]);
    await userEvent.click(CategoryButton("Area Selections"));
    Assert.deepEqual(Layout(), firstAreas);
    await userEvent.selectOptions(OrderBox(), "Level");
    await Click("Overworld Pals");
    const areas = Layout();
    act(() => {
        tabs.OpenPage(1, "Settings");
    });
    Assert.equal(screen.queryByRole("combobox", { name: "Order" }), null);
    act(() => {
        tabs.OpenPage(1, "RandomizerSettings");
    });
    Assert.deepEqual(Layout(), areas);
    act(() => {
        tabs.Add();
        tabs.OpenPage(2, "RandomizerSettings");
    });
    Assert.equal(OrderBox().value, "Name");
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.deepEqual(Layout(), areas);
    await userEvent.click(CategoryButton("Possible Pal Spawns"));
    Assert.deepEqual(Layout(), characters);
});