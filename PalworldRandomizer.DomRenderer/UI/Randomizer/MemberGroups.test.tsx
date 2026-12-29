import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { IGameLists } from "../Host/IGameLists.js";
import { IconPictures } from "../Icons/IconPictures.ts";
import { TestIconFiles } from "../Icons/TestIconFiles.ts";
import { NewSettings } from "../Settings/TestSettings.ts";
import { Click } from "../Shared/TestClicks.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import { TowerButtons } from "./TestCategory.tsx";
import { LamballArea, SmallGame } from "./TestGameLists.ts";
import { DrawMembers } from "./TestMemberPage.tsx";
import { AllOff } from "./TestRandomizerValues.ts";

/** The made-up game, in which the first alpha is a boss and the second additional symbol has no icon. */
const _game: IGameLists = {
    ...SmallGame,
    Characters: SmallGame.Characters.map(character => ({
        ...character, IsBoss: character.Symbol === "AlphaA",
        Icon: character.Symbol === "OtherB" ? null : character.Icon,
    })),
};

/** The switch of the group. */
function GroupSwitch(name: string): HTMLInputElement {
    return screen.getByRole("checkbox", { name });
}

/** Whether the switch of the group is mixed, and whether it is on. */
function StateOf(name: string): readonly boolean[] {
    const { indeterminate: isMixed, checked: isOn } = GroupSwitch(name);
    return [isMixed, isOn];
}

/** The tile of each member that shows. The switch of a group has the role of a checkbox too. */
function Tiles(): readonly HTMLElement[] {
    return screen.queryAllByRole("checkbox").filter(control => control.classList.contains("member-tile"));
}

/** The accessible name of the tile of each member that shows. */
function Members(): readonly (string | null)[] {
    return Tiles().map(tile => tile.getAttribute("aria-label"));
}

/** Whether each member that shows is on, as assistive technology tells it. */
function CheckedStates(): readonly (string | null)[] {
    return Tiles().map(tile => tile.getAttribute("aria-checked"));
}

/** Whether each member that shows is disabled. */
function MembersDisabled(): readonly boolean[] {
    return Tiles().map(tile => tile.matches(":disabled"));
}

/** The names of the open groups. */
function OpenGroups(): readonly (string | null | undefined)[] {
    return screen.queryAllByRole("button", { expanded: true }).map(button => button.lastChild?.textContent);
}

/** Puts the text into the search box. */
async function Search(text: string): Promise<void> {
    const box = screen.getByRole("searchbox");
    await userEvent.clear(box);
    await userEvent.type(box, text);
}

AddLayout();
AddVisibility();
afterEach(cleanup);

await test("a group opens to its members, of which each has a tile that changes this member alone", async () => {
    const randomizer = DrawMembers("PossiblePalSpawns", _game);
    Assert.deepEqual([Members(), OpenGroups()], [[], []]);
    await Click("Pals");
    Assert.deepEqual([Members(), OpenGroups()], [["Name of PalA, PalA", "Name of PalB, PalB"], ["Pals"]]);
    await userEvent.click(screen.getByRole("checkbox", { name: "Name of PalA, PalA" }));
    Assert.deepEqual(randomizer.State.getState().ChangedMembers, { SpawnPals: ["PalA"] });
    Assert.deepEqual(StateOf("Pals"), [true, false]);
    await userEvent.click(GroupSwitch("Pals"));
    Assert.deepEqual(randomizer.State.getState().ChangedMembers, {});
    Assert.deepEqual(StateOf("Pals"), [false, true]);
    Assert.deepEqual(CheckedStates(), ["true", "true"]);
});

await test("a click anywhere in the tile of a member turns it off and on", async () => {
    DrawMembers("AreaSelections", _game);
    await Click("Cages");
    await userEvent.click(screen.getByText("Cage:B"));
    Assert.deepEqual(CheckedStates(), ["true", "false"]);
    await userEvent.click(screen.getByText("Cage:B"));
    Assert.deepEqual(CheckedStates(), ["true", "true"]);
});

await test("a tile has the name in the language of the app over the symbol, and marks an alpha", async () => {
    DrawMembers("PossiblePalSpawns", _game);
    await Click("Alpha Pals");
    const tile = screen.getByRole("listitem");
    Assert.deepEqual(["Name of AlphaA", "Alpha Pal", "AlphaA"].map(text => within(tile).getAllByText(text).length),
        [1, 1, 1]);
    Assert.equal(within(tile).getByText("Name of AlphaA").lang, "en");
    Assert.deepEqual(Members(), ["Name of AlphaA, AlphaA, Alpha Pal"]);
    cleanup();
    DrawMembers("PossiblePalSpawns", _game, { Services: { Settings: NewSettings("de") } });
    await Click("Alpha Pals");
    Assert.deepEqual(Members(), ["AlphaA, Alpha Pal"]);
    Assert.equal(screen.getByText("AlphaA").lang, "");
});

await test("a name and a symbol can wrap between the words in them, but not before a number at the end", async () => {
    const characters = _game.Characters.map(character =>
        ({ ...character, Symbol: `RAID_${character.Symbol}_2`, Names: new Map([["en", "No_Name"]]) }));
    DrawMembers("PossiblePalSpawns", { ..._game, Characters: characters });
    await Click("Alpha Pals");
    const tile = screen.getByRole("listitem");
    Assert.deepEqual(Array.from(tile.querySelectorAll("wbr"), ({ previousSibling: before }) => before?.textContent),
        ["No_", "RAID_", "Alpha"]);
    Assert.deepEqual(Members(), ["No_Name, RAID_AlphaA_2, Alpha Pal"]);
});

await test("a search opens the groups with a match, and shows only the members that match", async () => {
    DrawMembers("PossiblePalSpawns", _game);
    await Click("Pals");
    await Search(" OTHER");
    Assert.deepEqual([OpenGroups(), Members()],
        [["Additional Symbols"], ["Name of OtherA, OtherA", "Name of OtherB, OtherB"]]);
    await Search("name of alpha");
    Assert.deepEqual([OpenGroups(), Members()], [["Alpha Pals"], ["Name of AlphaA, AlphaA, Alpha Pal"]]);
    await Click("Alpha Pals");
    Assert.deepEqual([OpenGroups(), Members()], [[], []]);
    await Click("Clear the search");
    Assert.deepEqual([OpenGroups(), Members()], [["Pals"], ["Name of PalA, PalA", "Name of PalB, PalB"]]);
    Assert.equal(document.querySelectorAll(".member-group").length, 19);
});

await test("a search finds a character by its symbol, also when its name does not hold it", async () => {
    const characters = _game.Characters.map(character => ({ ...character, Names: new Map([["en", "Made-up"]]) }));
    DrawMembers("PossiblePalSpawns", { ..._game, Characters: characters });
    await Search("palb");
    Assert.deepEqual([OpenGroups(), Members()], [["Pals"], ["Made-up, PalB"]]);
});

await test("a search without a match says so, and spaces search for nothing", async () => {
    DrawMembers("AreaSelections", _game);
    Assert.equal(screen.getByRole("status").textContent, "");
    await Search("no such area");
    Assert.equal(screen.getByText("No area matches.").getAttribute("role"), "status");
    Assert.equal(document.querySelector(".member-group"), null);
    await Search("  ");
    Assert.deepEqual([screen.getByRole("status").textContent, OpenGroups()], ["", []]);
});

await test("during a search, a click on the switch of a group sets its hidden members too", async () => {
    const randomizer = DrawMembers("PossiblePalSpawns", _game);
    await Search("OtherA");
    Assert.deepEqual(Members(), ["Name of OtherA, OtherA"]);
    await userEvent.click(GroupSwitch("Additional Symbols"));
    const { Values: values, ChangedMembers: changed } = randomizer.State.getState();
    Assert.deepEqual([values.SpawnAdditionalSymbols, changed], [true, {}]);
});

await test("the warning of the additional symbols shows with the group open and closed, and describes it", async () => {
    DrawMembers("PossiblePalSpawns", _game);
    const warning = EnglishTexts.SpawnAdditionalSymbolsWarning ?? "";
    Assert.ok(warning.length > 0);
    Assert.ok(screen.getByRole("checkbox", { name: "Additional Symbols", description: new RegExp(`${warning}$`) }));
    await Click("Additional Symbols");
    Assert.equal(screen.getAllByText(warning).length, 1);
});

await test("the tiles of a disabled group are disabled, and so is the area of Lamball At Start, with why", async () => {
    DrawMembers("AreaSelections", _game);
    await Click("Overworld Pals");
    Assert.deepEqual([Members()[0], MembersDisabled()], [LamballArea, [true, false, false]]);
    Assert.ok(screen.getByRole("checkbox", { name: LamballArea, description: "Unchanged by Lamball At Start" }));
    Assert.equal(screen.getAllByText("Unchanged by Lamball At Start").length, 1);
    cleanup();
    DrawMembers("AreaSelections", _game, { Values: { StartSheepBall: false } });
    await Click("Overworld Pals");
    Assert.deepEqual([MembersDisabled(), screen.queryAllByText(/^Unchanged by/).length], [[false, false, false], 0]);
    cleanup();
    DrawMembers("PossiblePalSpawns", _game, { Values: { MethodFull: false, MethodNone: true } });
    await Click("Pals");
    Assert.deepEqual(MembersDisabled(), [GroupSwitch("Pals").disabled, GroupSwitch("Pals").disabled]);
    cleanup();
    DrawMembers("PossiblePalSpawns", _game, { Values: AllOff("areas") });
    await Click("Alpha Pals");
    Assert.deepEqual([GroupSwitch("Alpha Pals").disabled, MembersDisabled()], [true, [true]]);
});

await test("the area of Lamball At Start shows as off and keeps its choice until that setting is off", async () => {
    const randomizer = DrawMembers("AreaSelections", _game);
    await Click("Overworld Pals");
    Assert.deepEqual([CheckedStates(), StateOf("Overworld Pals")], [["false", "true", "true"], [false, true]]);
    act(() => {
        randomizer.ChangeValue("StartSheepBall", false);
    });
    Assert.deepEqual([CheckedStates(), StateOf("Overworld Pals")], [["true", "true", "true"], [false, true]]);
});

await test("without a game, a note leads to Setup, and the switches of the groups work", async () => {
    const openSetup = mock.fn();
    const randomizer = DrawMembers("PossiblePalSpawns", null, { OnOpenSetup: openSetup });
    Assert.ok(screen.getByText(/needs the game files to show the single characters/));
    Assert.equal(screen.queryByRole("searchbox"), null);
    Assert.deepEqual(screen.getAllByRole("button").map(button => button.getAttribute("aria-label")),
        TowerButtons);
    await userEvent.click(GroupSwitch("Pals"));
    Assert.equal(randomizer.State.getState().Values.SpawnPals, false);
    Assert.equal(openSetup.mock.callCount(), 0);
    act(() => {
        randomizer.UseGameLists(_game);
    });
    Assert.ok(screen.getByRole("searchbox"));
    Assert.equal(screen.queryByText(/needs the game files/), null);
    Assert.ok(screen.getByRole("button", { name: "Pals" }));
});

await test("the app reads the icon of a tile only near the view, and draws a stand-in without one", async () => {
    const reportVisibility = AddVisibility();
    const files = new TestIconFiles({ "PalIcon/OtherA.png": "picture" });
    DrawMembers("PossiblePalSpawns", _game, { Services: { Icons: new IconPictures(files, Assert.ifError) } });
    await Click("Additional Symbols");
    Assert.deepEqual(files.Asked, []);
    Assert.equal(document.querySelectorAll(".missing-icon").length, 1);
    await act(async () => {
        reportVisibility(true);
        await Promise.resolve();
    });
    Assert.deepEqual(files.Asked, ["PalIcon/OtherA.png"]);
    act(() => {
        reportVisibility(false);
    });
    Assert.equal(document.querySelectorAll(".member-icon .game-icon").length, 0);
});