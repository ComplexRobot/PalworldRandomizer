import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { BackTitles, CategoryButton, DrawPage, MarkedTitles, OpenTitles, Scroller } from "./TestCategories.tsx";

/** The titles of the categories, in the order of the list. */
const _titles: readonly string[] = [
    "Randomize", "Area Group Type", "Spawn Group Settings", "Probability", "Possible Pal Spawns", "Level Adjustment",
    "Individual Count Multiplier", "Additional Settings",
];

/** The headings in the main part of the page. */
function Headings(): readonly (string | null)[] {
    const part = document.querySelector<HTMLElement>(".main-part");
    Assert.ok(part);
    return within(part).getAllByRole("heading").map(heading => heading.textContent);
}

/** Requires that the list marks the category with the title alone, and that its title is the one heading. */
function RequireShown(title: string): void {
    Assert.deepEqual(MarkedTitles(), _titles.map(other => other === title ? `${other}*` : other));
    Assert.deepEqual(Headings(), [title]);
}

/** Clicks the button of the name. */
async function Click(name: string): Promise<void> {
    await userEvent.click(screen.getByRole("button", { name }));
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("the page opens with Randomize, and each category opens in the same tab under its title", async () => {
    const { Tabs: tabs } = DrawPage("RandomizerSettings");
    RequireShown("Randomize");
    Assert.ok(within(screen.getByRole("region", { name: "Categories" })).getByRole("list"));

    for (const title of _titles) {
        await userEvent.click(CategoryButton(title));
        RequireShown(title);
    }

    Assert.equal(tabs.State.getState().Tabs.length, 1);
    Assert.deepEqual(await BackTitles(), _titles.slice(0, -1).reverse());
});

await test("back, forward and a pick in the list of back go through the opened categories", async () => {
    DrawPage("RandomizerSettings");
    await userEvent.click(CategoryButton("Probability"));
    await userEvent.click(CategoryButton("Level Adjustment"));
    await Click("Back");
    RequireShown("Probability");
    await Click("Forward");
    RequireShown("Level Adjustment");
    Assert.deepEqual(await BackTitles(), ["Probability", "Randomize"]);
    await userEvent.click(screen.getByRole("menuitem", { name: "Randomize" }));
    RequireShown("Randomize");
});

await test("each opened category starts at its top, also after a click on back", async () => {
    DrawPage("RandomizerSettings");

    for (const open of [() => userEvent.click(CategoryButton("Probability")), () => Click("Back")]) {
        Scroller().scrollTop = 40;
        await open();
        Assert.equal(Scroller().scrollTop, 0);
    }
});

await test("the list, the heading and the history name the categories in the language of the app", async () => {
    const page = DrawPage("RandomizerSettings");
    await userEvent.click(CategoryButton("Probability"));
    await BackTitles();
    page.DrawIn({ ...EnglishTexts, RandomizeCategoryName: "Zufall", ProbabilityCategoryName: "Wahrscheinlichkeit" });
    Assert.deepEqual(OpenTitles(), ["Zufall"]);
    Assert.deepEqual(Headings(), ["Wahrscheinlichkeit"]);
    Assert.equal(MarkedTitles()[3], "Wahrscheinlichkeit*");
});