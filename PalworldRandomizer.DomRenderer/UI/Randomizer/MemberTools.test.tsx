import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { Click } from "../Shared/TestClicks.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import { FilteredGame } from "./TestFilteredGame.ts";
import { ClickFilters, ClickValue, DrawMembers, OpenedGroups, TitlesOn } from "./TestMemberPage.tsx";

/** Chooses the order. */
async function Order(name: string): Promise<void> {
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Order" }), name);
}

/** The names of the active filters, by the buttons that remove them. */
function ActiveFilters(): readonly (string | undefined)[] {
    return screen.queryAllByRole("button", { name: /^Remove the filter/ })
        .map(button => button.getAttribute("aria-label")?.replace("Remove the filter ", ""));
}

/** The button that turns all matches on or off. */
function MatchButton(direction: "on" | "off"): HTMLElement {
    return screen.getByRole("button", { name: new RegExp(`^Turn ${direction} all matches`) });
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
    await ClickValue("Reverse the order");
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
    await ClickValue("3");
    Assert.deepEqual([ActiveFilters(), TitlesOn()], [["Fire", "Rarity 3"], ["Zebra*", "Zebra*"]]);
    Assert.ok(screen.getByRole("button", { name: "Filters (2)" }));
    await Click("Remove the filter Fire");
    Assert.deepEqual([ActiveFilters(), screen.getByRole<HTMLInputElement>("checkbox", { name: "Fire" }).checked],
        [["Rarity 3"], false]);
    Assert.ok(HasFocus(screen.getByRole("button", { name: "Filters (1)" })));
    await Click("Remove all filters");
    Assert.deepEqual([ActiveFilters(), OpenedGroups()], [[], ["Humans (Aggressive)"]]);
    Assert.ok(HasFocus(screen.getByRole("button", { name: "Filters" })));
});

await test("filters without a match say so, together with the search", async () => {
    DrawMembers("AreaSelections", FilteredGame);
    await ClickFilters();
    await ClickValue("1\u201310");
    Assert.deepEqual(ActiveFilters(), ["Level 1\u201310"]);
    await userEvent.type(screen.getByRole("searchbox"), "Cage");
    Assert.equal(screen.getByText("No area matches.").getAttribute("role"), "status");
    Assert.deepEqual(OpenedGroups(), []);
});

await test("the search finds an area by a character that spawns there", async () => {
    DrawMembers("AreaSelections", FilteredGame);
    await userEvent.type(screen.getByRole("searchbox"), "zebra");
    Assert.deepEqual(TitlesOn(), ["Field 10*"]);
});

await test("with the filter for on, a tile that the user turns off stays until the next change", async () => {
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    await ClickValue("On");
    await ClickValue("3");
    Assert.deepEqual(TitlesOn(), ["Zebra*", "Zebra*"]);
    await userEvent.click(screen.getByRole("checkbox", { name: "Zebra, PalC" }));
    Assert.deepEqual(TitlesOn(), ["Zebra", "Zebra*"]);
    await Click("Pals");
    Assert.deepEqual(OpenedGroups(), ["Alpha Pals"]);
    await ClickValue("Reverse the order");
    Assert.deepEqual(TitlesOn(), ["Zebra*"]);
});

await test("two buttons turn all matches on or off, also in closed groups, and nothing else", async () => {
    const randomizer = DrawMembers("PossiblePalSpawns", FilteredGame);
    Assert.equal(screen.queryByRole("button", { name: /all matches/ }), null);
    await ClickFilters();
    await ClickValue("Fire");
    await Click("Pals");
    Assert.equal(MatchButton("on").textContent, "Turn on all matches (0)");
    Assert.equal(MatchButton("on").getAttribute("aria-disabled"), "true");
    await userEvent.click(MatchButton("on"));
    Assert.deepEqual(randomizer.State.getState().ChangedMembers, {});
    await Click("Turn off all matches (3)");
    Assert.ok(HasFocus(MatchButton("off")));
    Assert.equal(screen.getByText("Turned off: 3").getAttribute("role"), "status");
    await ClickValue("Reverse the order");
    Assert.equal(screen.queryByText("Turned off: 3"), null);
    const { ChangedMembers: changed, Values: values } = randomizer.State.getState();
    Assert.deepEqual([values.SpawnPals, values.SpawnAlphas, values.SpawnHumans, changed], [false, false, true, {}]);
    await Click("Turn on all matches (3)");
    Assert.equal(randomizer.State.getState().Values.SpawnPals, true);
});

await test("the buttons leave the area of Lamball At Start and the members of a disabled group alone", async () => {
    DrawMembers("AreaSelections", FilteredGame);
    await ClickFilters();
    await ClickValue("1\u201310");
    Assert.deepEqual(TitlesOn(), ["Field 9*", "Field 10*", "Meadow"]);
    Assert.equal(MatchButton("off").textContent, "Turn off all matches (2)");
    cleanup();
    DrawMembers("PossiblePalSpawns", FilteredGame, { Values: {
        RandomizeField: false, RandomizeDungeons: false, RandomizeCages: false, RandomizeDungeonBosses: false,
        RandomizeFieldBosses: false, RandomizeEggs: false, RandomizeAllArea: false, RandomizeSingleSpawns: false,
    } });
    await ClickFilters();
    await ClickValue("Alpha Pal");
    Assert.deepEqual([TitlesOn(), MatchButton("off").textContent], [["Zebra*"], "Turn off all matches (0)"]);
});

await test("after another game is loaded, the filter for on or off goes by the members of that game", async () => {
    const randomizer = DrawMembers("PossiblePalSpawns", FilteredGame);
    await ClickFilters();
    await ClickValue("On");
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