import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddAreaSizes, SmallPage } from "../Docking/TestAreaSize.ts";
import { GoBack } from "../History/HistoryRules.ts";
import { OpenTitles } from "../History/TestHistoryList.ts";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { NewRandomizer } from "../Randomizer/TestRandomizerStore.ts";
import { Click, DoubleClick, DoubleClickPointers } from "../Shared/TestClicks.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TypeAtOnce } from "../Shared/TypeAtOnce.ts";
import { InHiddenCategory } from "./HiddenCategory.ts";
import { BackTitles, CategoryButton, DrawPage, MarkedTitles, ScrollDown, Scroller } from "./TestCategories.tsx";
import { NewServices } from "./TestServices.ts";

/** The titles of the categories, in the order of the list. */
const _titles: readonly string[] = [
    "Area Selections", "Area Group Type", "Spawn Group Settings", "Probability", "Possible Pal Spawns",
    "Level Adjustment", "Individual Count Multiplier", "Additional Settings",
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

/** The box with the level of the dungeons. */
function DungeonLevelBox(): HTMLInputElement {
    return screen.getByRole("spinbutton", { name: "Dungeon (%)" });
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("the page opens with Area Selections, and each category opens in the same tab under its title", async () => {
    const { Tabs: tabs } = DrawPage("RandomizerSettings");
    RequireShown("Area Selections");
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
    Assert.deepEqual(await BackTitles(), ["Probability", "Area Selections"]);
    await userEvent.click(screen.getByRole("menuitem", { name: "Area Selections" }));
    RequireShown("Area Selections");
});

await test("a category starts at its top and then opens where the user left it, whatever opens it", async () => {
    DrawPage("RandomizerSettings");
    ScrollDown(Scroller(), 40);
    await userEvent.click(CategoryButton("Probability"));
    Assert.equal(Scroller().scrollTop, 0);
    ScrollDown(Scroller(), 70);
    const steps: readonly (readonly [() => Promise<void>, number])[] = [
        [() => Click("Back"), 40],
        [() => Click("Forward"), 70],
        [() => userEvent.click(CategoryButton("Area Selections")), 40],
        [() => userEvent.click(CategoryButton("Probability")), 70],
        [() => userEvent.click(CategoryButton("Level Adjustment")), 0],
    ];

    for (const [open, top] of steps) {
        await open();
        Assert.equal(Scroller().scrollTop, top);
    }

    Assert.deepEqual(await BackTitles(), ["Probability", "Area Selections", "Probability", "Area Selections"]);
    const [, areas] = screen.getAllByRole("menuitem");
    Assert.ok(areas);
    await userEvent.click(areas);
    RequireShown("Area Selections");
    Assert.equal(Scroller().scrollTop, 40);
});

await test("the list, the heading and the history name the categories in the language of the app", async () => {
    const page = DrawPage("RandomizerSettings");
    await userEvent.click(CategoryButton("Probability"));
    await BackTitles();
    page.DrawIn({
        ...EnglishTexts, AreaSelectionsCategoryName: "Gebiete", ProbabilityCategoryName: "Wahrscheinlichkeit",
    });
    Assert.deepEqual(OpenTitles(), ["Gebiete"]);
    Assert.deepEqual(Headings(), ["Wahrscheinlichkeit"]);
    Assert.equal(MarkedTitles()[3], "Wahrscheinlichkeit*");
});

await test("a hidden category follows the language and the settings", async () => {
    const services = NewServices();
    const page = DrawPage("RandomizerSettings", services);
    await userEvent.click(CategoryButton("Level Adjustment"));
    await userEvent.click(CategoryButton("Probability"));
    act(() => {
        services.Randomizer.ChangeValue("DungeonLevel", 77);
    });
    page.DrawIn({ ...EnglishTexts, LevelAdjustmentCategoryName: "Stufen" });
    await userEvent.click(CategoryButton("Stufen"));
    Assert.deepEqual(Headings(), ["Stufen"]);
    Assert.equal(DungeonLevelBox().value, "77");
});

await test("a page or a category that opens gives the focus to no number box", async () => {
    DrawPage("RandomizerSettings", NewServices({ Randomizer: NewRandomizer({ RandomSeedLocked: true }) }));
    Assert.ok(HasFocus(Scroller()));

    for (const title of _titles) {
        const button = CategoryButton(title);
        await userEvent.click(button);
        Assert.ok(HasFocus(button), title);
    }

    Assert.ok(screen.getByRole("spinbutton", { name: "Random Seed: Seed" }).matches(":enabled"));
    await Click("Back");
    Assert.ok(HasFocus(screen.getByRole("button", { name: "Back" })));
});

await test("an unfinished entry counts for its own setting when the way back opens another category", async () => {
    const services = NewServices();
    const { Tabs: tabs } = DrawPage("RandomizerSettings", services);
    await userEvent.click(CategoryButton("Individual Count Multiplier"));
    await userEvent.click(CategoryButton("Level Adjustment"));
    TypeAtOnce(DungeonLevelBox(), "77");
    act(() => {
        tabs.ChangeHistory(1, GoBack);
    });
    const shown = screen.getAllByRole<HTMLInputElement>("spinbutton", { name: /\(%\)$/ }).map(box => box.value);
    Assert.deepEqual(shown, shown.map(() => "100"));
    const { DungeonLevel: level, FieldCount: count } = services.Randomizer.State.getState().Values;
    Assert.deepEqual([level, count], [77, 100]);
});

await test("a category has the focus after a click on a text, and the Tab key stops there first", async () => {
    DrawPage("RandomizerSettings");
    const description = screen.getByText(/^Affects all spawns outside/);

    for (const text of [screen.getByRole("heading", { name: "Area Selections" }), description]) {
        CategoryButton("Area Selections").focus();
        await userEvent.click(text);
        Assert.ok(HasFocus(Scroller()));
    }

    await userEvent.tab();
    Assert.ok(HasFocus(screen.getByRole("checkbox", { name: "Overworld Pals" })));
    await userEvent.tab({ shift: true });
    Assert.ok(HasFocus(Scroller()));
    await userEvent.tab({ shift: true });
    Assert.ok(HasFocus(CategoryButton("Additional Settings")));
});

await test("the Tab key stops at a category whose controls are all disabled", async () => {
    DrawPage("RandomizerSettings", NewServices({ Randomizer: NewRandomizer({ MethodNone: true }) }));
    await userEvent.click(CategoryButton("Probability"));
    Assert.ok(Scroller().querySelector(`:is(input, select):enabled:not(${InHiddenCategory})`) === null);
    CategoryButton("Additional Settings").focus();
    await userEvent.tab();
    Assert.ok(HasFocus(screen.getByRole("group", { name: "the main part" })));
    Assert.ok(HasFocus(Scroller()));
});

await test("a double-click or a double tap on a category opens no other one", () => {
    DoubleClickPointers.forEach(pointer => {
        DrawPage("RandomizerSettings");
        DoubleClick(pointer, CategoryButton("Level Adjustment"), () => CategoryButton("Possible Pal Spawns"));
        RequireShown("Level Adjustment");
        Assert.ok(screen.getByRole("button", { name: "Back" }));
        cleanup();
    });
});

await test("in a small page, a second click changes no setting and opens no category", () => {
    const reportSize = AddAreaSizes();
    DoubleClickPointers.forEach(pointer => {
        const texts: string[] = [];
        DrawPage("RandomizerSettings", NewServices({ Randomizer: NewRandomizer({}, texts) }));
        reportSize(...SmallPage);
        DoubleClick(pointer, screen.getByRole("button", { name: "Categories" }), () => CategoryButton("Probability"));
        Assert.equal(MarkedTitles()[0], "Area Selections*");
        Assert.equal(getComputedStyle(Scroller()).visibility, "hidden");
        DoubleClick(pointer, CategoryButton("Possible Pal Spawns"),
            () => screen.getByRole("checkbox", { name: "Humans (Aggressive)" }));
        Assert.deepEqual(Headings(), ["Possible Pal Spawns"]);
        Assert.deepEqual(texts, []);
        cleanup();
    });
    AddLayout();
});