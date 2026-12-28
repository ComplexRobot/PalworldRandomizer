import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { IGameLists } from "../Host/IGameLists.js";
import { IconPictures } from "../Icons/IconPictures.ts";
import { TestIconFiles } from "../Icons/TestIconFiles.ts";
import type { IPageServices } from "../Pages/IPageServices.ts";
import { RandomizerSettingsPage } from "../Pages/RandomizerSettingsPage.tsx";
import { NewServices } from "../Pages/TestServices.ts";
import { NewSettings } from "../Settings/TestSettings.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import type { SettingValues } from "./SettingValues.ts";
import { LamballArea, SmallGame } from "./TestGameLists.ts";
import { NewRandomizer } from "./TestRandomizerStore.ts";

/** The made-up game, in which the first alpha is a boss and the second additional symbol has no icon. */
const _game: IGameLists = {
    ...SmallGame,
    Characters: SmallGame.Characters.map(character => ({
        ...character, IsBoss: character.Symbol === "AlphaA",
        Icon: character.Symbol === "OtherB" ? null : character.Icon,
    })),
};

/** What a test changes of the page. */
interface IPageChanges {
    /** The changes of the default values. */
    readonly Values?: SettingValues;

    /** The loaded game, or null for none. */
    readonly Lists?: IGameLists | null;

    /** The changes of the services. */
    readonly Services?: Partial<IPageServices>;
}

/** Draws the category, and returns the settings and the action that opens Setup. */
function Draw(category: RandomizerCategory, changes: IPageChanges = {}) {
    const { Values: values = {}, Lists: lists = _game, Services: services = {} } = changes;
    const randomizer = NewRandomizer(values);
    const openSetup = mock.fn();
    randomizer.UseGameLists(lists);
    render(<RandomizerSettingsPage Category={category} Services={NewServices({ Randomizer: randomizer, ...services })}
        Texts={EnglishTexts} OnOpenSetup={openSetup} />);
    return { Randomizer: randomizer, OpenSetup: openSetup };
}

/** Clicks the button with the name. */
async function Click(name: string): Promise<void> {
    await userEvent.click(screen.getByRole("button", { name }));
}

/** The switch of the group. */
function GroupSwitch(name: string): HTMLInputElement {
    return screen.getByRole("checkbox", { name });
}

/** Whether the switch of the group is mixed, and whether it is on. */
function StateOf(name: string): readonly boolean[] {
    const { indeterminate: isMixed, checked: isOn } = GroupSwitch(name);
    return [isMixed, isOn];
}

/** The accessible name of the switch of each member that shows. */
function Members(): readonly (string | null)[] {
    return screen.queryAllByRole("switch").map(member => member.getAttribute("aria-label"));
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

await test("a group opens to its members, of which each has a switch that changes this member alone", async () => {
    const { Randomizer: randomizer } = Draw("PossiblePalSpawns");
    Assert.deepEqual([Members(), OpenGroups()], [[], []]);
    await Click("Pals");
    Assert.deepEqual([Members(), OpenGroups()], [["Name of PalA, PalA", "Name of PalB, PalB"], ["Pals"]]);
    await userEvent.click(screen.getByRole("switch", { name: "Name of PalA, PalA" }));
    Assert.deepEqual(randomizer.State.getState().ChangedMembers, { SpawnPals: ["PalA"] });
    Assert.deepEqual(StateOf("Pals"), [true, false]);
    await userEvent.click(GroupSwitch("Pals"));
    Assert.deepEqual(randomizer.State.getState().ChangedMembers, {});
    Assert.deepEqual(StateOf("Pals"), [false, true]);
    Assert.deepEqual(screen.getAllByRole<HTMLInputElement>("switch").map(member => member.checked), [true, true]);
});

await test("a click anywhere in the row of a member turns its switch", async () => {
    Draw("AreaSelections");
    await Click("Cages");
    await userEvent.click(screen.getByText("Cage:B"));
    Assert.deepEqual(screen.getAllByRole<HTMLInputElement>("switch").map(member => member.checked), [true, false]);
});

await test("a row has the name in the language of the app over the symbol, and marks a boss", async () => {
    Draw("PossiblePalSpawns");
    await Click("Normal Bosses");
    const row = screen.getByRole("listitem");
    Assert.deepEqual(["Name of AlphaA", "Boss", "AlphaA"].map(text => within(row).getAllByText(text).length),
        [1, 1, 1]);
    Assert.equal(within(row).getByText("Name of AlphaA").lang, "en");
    Assert.deepEqual(Members(), ["Name of AlphaA, AlphaA, Boss"]);
    cleanup();
    Draw("PossiblePalSpawns", { Services: { Settings: NewSettings("de") } });
    await Click("Normal Bosses");
    Assert.deepEqual(Members(), ["AlphaA, Boss"]);
    Assert.equal(screen.getByText("AlphaA").lang, "");
});

await test("a search opens the groups with a match, and shows only the members that match", async () => {
    Draw("PossiblePalSpawns");
    await Click("Pals");
    await Search(" OTHER");
    Assert.deepEqual([OpenGroups(), Members()],
        [["Additional Symbols"], ["Name of OtherA, OtherA", "Name of OtherB, OtherB"]]);
    await Search("name of alpha");
    Assert.deepEqual([OpenGroups(), Members()], [["Normal Bosses"], ["Name of AlphaA, AlphaA, Boss"]]);
    await Click("Normal Bosses");
    Assert.deepEqual([OpenGroups(), Members()], [[], []]);
    await Click("Clear the search");
    Assert.deepEqual([OpenGroups(), Members()], [["Pals"], ["Name of PalA, PalA", "Name of PalB, PalB"]]);
    Assert.equal(screen.getAllByRole("checkbox").length, 19);
});

await test("a search finds a character by its symbol, also when its name does not hold it", async () => {
    const characters = _game.Characters.map(character => ({ ...character, Names: new Map([["en", "Made-up"]]) }));
    Draw("PossiblePalSpawns", { Lists: { ..._game, Characters: characters } });
    await Search("palb");
    Assert.deepEqual([OpenGroups(), Members()], [["Pals"], ["Made-up, PalB"]]);
});

await test("a search without a match says so, and spaces search for nothing", async () => {
    Draw("AreaSelections");
    Assert.equal(screen.getByRole("status").textContent, "");
    await Search("no such area");
    Assert.equal(screen.getByRole("status").textContent, "No area matches the search.");
    Assert.equal(screen.queryByRole("checkbox"), null);
    await Search("  ");
    Assert.deepEqual([screen.getByRole("status").textContent, OpenGroups()], ["", []]);
});

await test("during a search, a click on the switch of a group sets its hidden members too", async () => {
    const { Randomizer: randomizer } = Draw("PossiblePalSpawns");
    await Search("OtherA");
    Assert.deepEqual(Members(), ["Name of OtherA, OtherA"]);
    await userEvent.click(GroupSwitch("Additional Symbols"));
    const { Values: values, ChangedMembers: changed } = randomizer.State.getState();
    Assert.deepEqual([values.SpawnAdditionalSymbols, changed], [true, {}]);
});

await test("the warning of the additional symbols shows with the group open and closed, and describes it", async () => {
    Draw("PossiblePalSpawns");
    const warning = EnglishTexts.SpawnAdditionalSymbolsWarning ?? "";
    Assert.ok(warning.length > 0);
    Assert.ok(screen.getByRole("checkbox", { name: "Additional Symbols", description: new RegExp(`${warning}$`) }));
    await Click("Additional Symbols");
    Assert.equal(screen.getAllByText(warning).length, 1);
});

await test("the members of a disabled group are disabled, and so is the area of Lamball At Start", async () => {
    Draw("AreaSelections");
    await Click("Overworld Pals");
    Assert.deepEqual(screen.getAllByRole("switch").filter(member => member.matches(":disabled"))
        .map(member => member.getAttribute("aria-label")), [LamballArea]);
    cleanup();
    Draw("PossiblePalSpawns", { Values: { MethodFull: false, MethodNone: true } });
    await Click("Pals");
    Assert.deepEqual(screen.getAllByRole("switch").map(member => member.matches(":disabled")),
        [GroupSwitch("Pals").disabled, GroupSwitch("Pals").disabled]);
    cleanup();
    Draw("PossiblePalSpawns", { Values: { RandomizeField: false, RandomizeDungeons: false, RandomizeCages: false,
        RandomizeDungeonBosses: false, RandomizeFieldBosses: false, RandomizeEggs: false, RandomizeAllArea: false,
        RandomizeSingleSpawns: false } });
    await Click("Normal Bosses");
    Assert.deepEqual([GroupSwitch("Normal Bosses").disabled, screen.getByRole("switch").matches(":disabled")],
        [true, true]);
});

await test("without a game, a note leads to Setup, and the switches of the groups work", async () => {
    const { Randomizer: randomizer, OpenSetup: openSetup } = Draw("PossiblePalSpawns", { Lists: null });
    Assert.ok(screen.getByText(/needs the game files to show the single characters/));
    Assert.deepEqual([screen.queryByRole("searchbox"), screen.queryByRole("button")], [null, null]);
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

await test("the app reads the icon of a row only while it is in view, and draws a stand-in without one", async () => {
    const reportVisibility = AddVisibility();
    const files = new TestIconFiles({ "PalIcon/OtherA.png": "picture" });
    Draw("PossiblePalSpawns", { Services: { Icons: new IconPictures(files, Assert.ifError) } });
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