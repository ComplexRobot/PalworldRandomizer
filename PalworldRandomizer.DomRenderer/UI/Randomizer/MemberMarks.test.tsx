import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { act, cleanup, screen } from "@testing-library/react";
import type { IGameLists } from "../Host/IGameLists.js";
import type { IGameWords } from "../Host/IGameWords.js";
import { IconPictures } from "../Icons/IconPictures.ts";
import { TestIconFiles } from "../Icons/TestIconFiles.ts";
import { NewSettings } from "../Settings/TestSettings.ts";
import { Click } from "../Shared/TestClicks.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import { SmallGame } from "./TestGameLists.ts";
import { ClickFilters, ClickValue, DrawMembers, ValueButton } from "./TestMemberPage.tsx";

/** The words of the game in English. */
const _words: IGameWords = {
    Alpha: "Alpha", Predator: "Rampaging", HumanBoss: "Wanted", TowerBoss: null, Element: "Type",
    WorkSuitability: "Work", Level: "Level", PalpediaNumber: "No.",
    Elements: new Map([["Fire", "Fire"]]), WorkKinds: new Map(),
};

/** A game with an alpha, a predator of the type Fire and the boss of a tower. German has its own word for an alpha. */
const _game: IGameLists = {
    ...SmallGame,
    Characters: SmallGame.Characters.map(character => ({
        ...character,
        IsBoss: character.Symbol !== "PalA" && character.Symbol !== "PalB",
        Kind: character.Symbol === "OtherA" ? "Predator" : character.Symbol === "OtherB" ? "TowerBoss" : null,
        Elements: character.Symbol === "OtherA" ? ["Fire"] : [],
    })),
    ElementTypes: [{ Name: "Fire", Icon: "Fire.png" }],
    AlphaIcon: "Alpha.png",
    Words: new Map([["en", _words], ["de", { ..._words, Alpha: "Alpha-Pal" }], ["fr", _words]]),
};

/** The pictures of a host with these icons. */
function PicturesOf(...names: readonly string[]): IconPictures {
    return new IconPictures(new TestIconFiles(Object.fromEntries(names.map(name => [name, name]))), Assert.ifError);
}

/** The accessible name of each tile that shows, and the words that it shows for the marks. */
function Marks(): readonly unknown[] {
    return Array.from(document.querySelectorAll(".member-tile"), tile =>
        [tile.getAttribute("aria-label"),
            ...Array.from(tile.querySelectorAll(".kind-word"), word => word.textContent)]);
}

AddLayout();
const _reportVisibility: (isVisible: boolean) => void = AddVisibility();
afterEach(cleanup);

await test("a tile shows the symbol for an alpha with its word as the tooltip, and the word for its kind", async () => {
    DrawMembers("PossiblePalSpawns", _game, { Services: { Icons: PicturesOf("Alpha.png") } });
    await Click("Additional Symbols");
    Assert.equal(screen.queryByTitle("Alpha"), null);
    act(() => {
        _reportVisibility(true);
    });
    await act(() => NextTurn());
    Assert.deepEqual(Marks(), [["Name of OtherA, OtherA, Alpha, Rampaging, Fire", "Rampaging"],
        ["Name of OtherB, OtherB, Alpha, Tower Boss", "Tower Boss"]]);
    Assert.deepEqual(["Rampaging", "Tower Boss"].map(word => screen.getByText(word).lang), ["en", ""]);
    Assert.deepEqual(screen.getAllByTitle("Alpha").map(mark => mark.querySelectorAll("img").length), [1, 1]);
    await Click("Pals");
    act(() => {
        _reportVisibility(true);
    });
    Assert.equal(screen.getAllByTitle("Alpha").length, 2);
});

await test("without a picture of the symbol, the tile shows the word for an alpha", async () => {
    DrawMembers("PossiblePalSpawns", _game);
    await Click("Alpha Pals");
    await act(() => NextTurn());
    Assert.deepEqual([Marks(), screen.queryByTitle("Alpha")], [[["Name of AlphaA, AlphaA, Alpha", "Alpha"]], null]);
});

await test("the group of the alphas has the word of the game in a language that has one of its own", () => {
    for (const [code, label] of [["en", "Alpha Pals"], ["de", "Alpha-Pal"], ["fr", "Alpha Pals"]] as const) {
        DrawMembers("PossiblePalSpawns", _game, { Services: { Settings: NewSettings(code) } });
        Assert.ok(screen.getByRole("button", { name: label }), code);
        cleanup();
    }
});

await test("an element type shows its picture beside its word, or the word alone", async () => {
    for (const [pictures, count] of [[PicturesOf("Fire.png"), 1], [PicturesOf(), 0]] as const) {
        DrawMembers("PossiblePalSpawns", _game, { Services: { Icons: pictures } });
        await ClickFilters();
        await act(() => NextTurn());
        Assert.equal(ValueButton("Fire").querySelectorAll("img").length, count);
        await ClickValue("Fire");
        const active = screen.getByRole("button", { name: "Remove the filter: Showing Fire" });
        Assert.equal(active.querySelectorAll("img").length, count);
        cleanup();
    }
});