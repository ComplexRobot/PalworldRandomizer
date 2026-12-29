import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { Click } from "../Shared/TestClicks.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import { FilteredGame } from "./TestFilteredGame.ts";
import {
    ClickFilters, ClickReverse, ClickValue, DrawMembers, OpenedGroups, TitlesOn, ValueButton,
} from "./TestMemberPage.tsx";

/** Chooses the order. */
async function Order(name: string): Promise<void> {
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Order" }), name);
}

/** The names of the active filters, by the buttons that remove them. */
function ActiveFilters(): readonly (string | undefined)[] {
    return screen.queryAllByRole("button", { name: /^Remove the filter/ })
        .map(button => NameOf(button)?.replace("Remove the filter: ", ""));
}

/** The name of the button for a screen reader. */
function NameOf(button: HTMLElement): string | null {
    return button.getAttribute("aria-label");
}

/** What stands in the button of the value after the symbol of its choice: the class of each element and the texts. */
function PartsOf(value: string): readonly (string | null)[] {
    return Array.from(ValueButton(value).childNodes, part =>
        part instanceof Element ? part.getAttribute("class") : part.textContent).slice(1);
}

/** The tick box for all members that show, or null while nothing filters. */
function ShownBox(): HTMLElement | null {
    return screen.queryByRole("checkbox", { name: /elect all shown/ });
}

/** The state of the tick box and what a click on it would do, by its name, which is also its tooltip. */
function ShownLook(): readonly (string | null | undefined)[] {
    const box = ShownBox();
    Assert.equal(box?.title, box?.getAttribute("aria-label"));
    return [box?.getAttribute("aria-checked"), box?.title];
}

/** Clicks the tick box for all members that show. */
async function ClickShown(): Promise<void> {
    await userEvent.click(screen.getByRole("checkbox", { name: /elect all shown/ }));
}

AddLayout();
AddVisibility();
afterEach(cleanup);

await test("the user chooses the order of the characters and turns it around", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    Assert.deepEqual(screen.getAllByRole("option").map(option => option.textContent),
        ["Palpedia number", "Name", "Rarity"]);
    await Click("Pals");
    Assert.deepEqual(TitlesOn(), ["Zebra*", "apple*"]);
    await Order("Name");
    Assert.deepEqual(TitlesOn(), ["apple*", "Zebra*"]);
    await ClickReverse();
    Assert.deepEqual(TitlesOn(), ["Zebra*", "apple*"]);
    await Order("Rarity");
    Assert.deepEqual(TitlesOn(), ["Zebra*", "apple*"]);
});

await test("the word of the game names the order by level", () => {
    DrawMembers("AreaSelections", FilteredGame);
    Assert.deepEqual(screen.getAllByRole("option").map(option => option.textContent), ["Name", "By level"]);
});

await test("filters open the groups with a match, and the user removes one or all of them", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await Click("Humans (Aggressive)");
    await ClickFilters();
    await ClickValue("Fire");
    Assert.deepEqual([OpenedGroups(), TitlesOn()], [["Pals", "Alpha Pals"], ["Zebra*", "apple*", "Zebra*"]]);
    await ClickValue("Rarity 3");
    Assert.deepEqual([ActiveFilters(), TitlesOn()], [["Showing Fire", "Showing Rarity 3"], ["Zebra*", "Zebra*"]]);
    await ClickFilters();
    Assert.deepEqual(ActiveFilters(), ["Showing Fire", "Showing Rarity 3"]);
    await ClickFilters();
    Assert.ok(screen.getByRole("button", { name: "Filters (2)" }));
    await Click("Remove the filter: Showing Fire");
    Assert.deepEqual([ActiveFilters(), NameOf(ValueButton("Fire"))], [["Showing Rarity 3"], "No filter for Fire"]);
    Assert.ok(HasFocus(screen.getByRole("button", { name: "Remove the filter: Showing Rarity 3" })));
    await Click("Remove all filters");
    Assert.deepEqual([ActiveFilters(), OpenedGroups()], [[], ["Humans (Aggressive)"]]);
    Assert.ok(HasFocus(screen.getByRole("button", { name: "Filters" })));
});

await test("a removed filter hands the focus to the one beside it, and the only one to Filters", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();

    for (const value of ["Fire", "Nocturnal", "Rarity 3"]) {
        await ClickValue(value);
    }

    for (const [removed, focused] of [
        ["Remove the filter: Showing Nocturnal", "Remove the filter: Showing Rarity 3"],
        ["Remove the filter: Showing Rarity 3", "Remove the filter: Showing Fire"],
        ["Remove the filter: Showing Fire", "Filters"],
    ] as const) {
        await Click(removed);
        Assert.ok(HasFocus(screen.getByRole("button", { name: focused })), focused);
    }
});

await test("each click or press of Space takes a value from nothing to included, to excluded and back", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    const states = [
        ["Showing Fire", ["Zebra*", "apple*", "Zebra*"], ["Showing Fire"]],
        ["Hiding Fire", ["HumanA*", "Mia*", "Mia*"], ["Hiding Fire"]],
        ["No filter for Fire", [], []],
    ];
    const reached: unknown[] = [];
    const ways = [() => ClickValue("Fire"), () => userEvent.keyboard(" ")];

    for (const press of ways.flatMap(way => states.map(() => way))) {
        await press();
        reached.push([NameOf(ValueButton("Fire")), TitlesOn(), ActiveFilters()]);
    }

    Assert.deepEqual(reached, [...states, ...states]);
    Assert.ok(HasFocus(ValueButton("Fire")));
});

await test("each state of a value has a symbol of its own, which a screen reader skips", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    const symbols: (string | undefined)[] = [];

    for (const press of [() => Promise.resolve(), () => ClickValue("Fire"), () => ClickValue("Fire")]) {
        await press();
        const mark = ValueButton("Fire").querySelector("svg.choice-mark[aria-hidden=\"true\"]");
        symbols.push(mark?.innerHTML);
    }

    Assert.ok(symbols.every(symbol => symbol !== undefined && symbol !== ""));
    Assert.equal(new Set(symbols).size, symbols.length);
});

await test("a value has the picture of the game before its word, or the word alone", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    Assert.deepEqual(["Fire", "Watering", "Nocturnal"].map(PartsOf),
        [["game-icon", "Fire"], ["game-icon", "Watering"], ["game-icon", "Nocturnal"]]);
    Assert.deepEqual(["Grass", "Mining", "Haunting", "Selected"].map(PartsOf),
        [["Grass"], ["Mining"], ["Haunting"], ["Selected"]]);
});

await test("the filter for the selected members shows these or the others", async () => {
    const randomizer = DrawMembers("PossiblePalSpawns", FilteredGame);
    act(() => {
        randomizer.ChangeMembers(new Map([["SpawnPals", ["PalC"]]]), false);
    });
    await ClickFilters();
    await ClickValue("Selected");
    Assert.ok(!TitlesOn().includes("Zebra"));
    await ClickValue("Selected");
    Assert.deepEqual([TitlesOn(), ActiveFilters()], [["Zebra"], ["Hiding Selected"]]);
    await Click("Remove the filter: Hiding Selected");
    Assert.deepEqual([TitlesOn(), ActiveFilters()], [[], []]);
});

await test("filters without a match say so, together with the search", async () => {
    DrawMembers("AreaSelections", FilteredGame);
    await ClickFilters();
    await ClickValue("Level 1\u201310");
    Assert.deepEqual(ActiveFilters(), ["Showing Level 1\u201310"]);
    await userEvent.type(screen.getByRole("searchbox"), "Cage");
    Assert.equal(screen.getByText("No area matches.").getAttribute("role"), "status");
    Assert.deepEqual(OpenedGroups(), []);
});

await test("the search finds an area by a character that spawns there", async () => {
    DrawMembers("AreaSelections", FilteredGame);
    await userEvent.type(screen.getByRole("searchbox"), "zebra");
    Assert.deepEqual(TitlesOn(), ["Field 10*"]);
});

await test("with the filter for the selected members, a tile turned off stays until the next change", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    await ClickValue("Selected");
    await ClickValue("Rarity 3");
    Assert.deepEqual(TitlesOn(), ["Zebra*", "Zebra*"]);
    await userEvent.click(screen.getByRole("checkbox", { name: "Zebra, PalC, Fire" }));
    Assert.deepEqual(TitlesOn(), ["Zebra", "Zebra*"]);
    await Click("Pals");
    Assert.deepEqual(OpenedGroups(), ["Alpha Pals"]);
    await ClickReverse();
    Assert.deepEqual(TitlesOn(), ["Zebra*"]);
});

await test("a tick box turns all members that show on or off, also in closed groups, and nothing else", async () => {
    const randomizer = DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    Assert.equal(ShownBox(), null);
    await ClickValue("Fire");
    await Click("Pals");
    Assert.deepEqual(ShownLook(), ["true", "Deselect all shown (3)"]);
    await ClickShown();
    Assert.deepEqual(ShownLook(), ["false", "Select all shown (3)"]);
    const { ChangedMembers: changed, Values: values } = randomizer.State.getState();
    Assert.deepEqual([values.SpawnPals, values.SpawnAlphas, values.SpawnHumans, changed], [false, false, true, {}]);
    await userEvent.click(screen.getByRole("checkbox", { name: "Zebra, BOSS_PalC, Alpha Pal, Fire" }));
    Assert.deepEqual(ShownLook(), ["mixed", "Select all shown (2)"]);
    await ClickShown();
    Assert.deepEqual([ShownLook(), randomizer.State.getState().Values.SpawnPals],
        [["true", "Deselect all shown (3)"], true]);
});

await test("the search alone shows the tick box, which is disabled without a match", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await userEvent.type(screen.getByRole("searchbox"), "zebra");
    Assert.deepEqual(ShownLook(), ["true", "Deselect all shown (2)"]);
    await userEvent.type(screen.getByRole("searchbox"), "s");
    Assert.deepEqual([ShownLook(), ShownBox()?.matches(":disabled")], [["false", "Select all shown (0)"], true]);
});

await test("with the filter for the selected members, all tiles stay after a click on the tick box", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    await ClickValue("Selected");
    const before = TitlesOn();
    await ClickShown();
    Assert.deepEqual(TitlesOn(), before.map(title => title.replace("*", "")));
    await ClickShown();
    Assert.deepEqual(TitlesOn(), before);
});

await test("the tick box leaves the area of Lamball At Start and the members of a disabled group alone", async () => {
    DrawMembers("AreaSelections", FilteredGame);
    await ClickFilters();
    await ClickValue("Level 1\u201310");
    Assert.deepEqual([TitlesOn(), ShownLook()],
        [["Field 9*", "Field 10*", "Meadow"], ["true", "Deselect all shown (2)"]]);
    cleanup();
    DrawMembers("PossiblePalSpawns", FilteredGame, { Values: {
        RandomizeField: false, RandomizeDungeons: false, RandomizeCages: false, RandomizeDungeonBosses: false,
        RandomizeFieldBosses: false, RandomizeEggs: false, RandomizeAllArea: false, RandomizeSingleSpawns: false,
    } });
    await ClickFilters();
    await ClickValue("Alpha Pal");
    Assert.deepEqual([TitlesOn(), ShownLook(), ShownBox()?.matches(":disabled")],
        [["Zebra*"], ["true", "Deselect all shown (0)"], true]);
});

await test("after another game is loaded, the filter for the selected members goes by it", async () => {
    const randomizer = DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    await ClickValue("Selected");
    act(() => {
        randomizer.UseGameLists({ ...FilteredGame, Characters: FilteredGame.Characters.map(character =>
            ({ ...character, Symbol: `New${character.Symbol}` })) });
    });
    Assert.equal(TitlesOn().length, FilteredGame.Characters.length);
});

await test("a member that the group lacks in the loaded game changes nothing", () => {
    const randomizer = DrawMembers("PossiblePalSpawns", FilteredGame);
    const before = randomizer.State.getState();
    Assert.throws(() => {
        randomizer.ChangeMembers(new Map([["SpawnPals", ["PalA", "Unknown"]]]), false);
    }, /SpawnPals .* Unknown/);
    Assert.equal(randomizer.State.getState(), before);
});