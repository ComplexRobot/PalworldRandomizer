import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup } from "@testing-library/react";
import { Settle } from "../GameFiles/TestSettle.ts";
import { PicturesOf } from "../Icons/TestIconFiles.ts";
import { Click } from "../Shared/TestClicks.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import { FilteredGame } from "./TestFilteredGame.ts";
import { DrawMembers } from "./TestMemberPage.tsx";

AddLayout();
afterEach(cleanup);

/** What each tile says, and the tooltip of each symbol on it with the number of its pictures. */
function Tiles(): readonly unknown[] {
    return Array.from(document.querySelectorAll(".member-tile"), tile => [tile.getAttribute("aria-label"),
        ...Array.from(tile.querySelectorAll<HTMLElement>(".element-mark"), symbol =>
            [symbol.title, symbol.querySelectorAll("img").length])]);
}

/** Tells the page by the function whether the tiles are near the view, and waits for the pictures. */
async function Report(reportVisibility: (isVisible: boolean) => void, isVisible: boolean): Promise<void> {
    act(() => {
        reportVisibility(isVisible);
    });
    await Settle();
}

await test("a tile shows the symbol of each element type once it is near the view, and says every type", async () => {
    const reportVisibility = AddVisibility();
    DrawMembers("PossiblePalSpawns", FilteredGame, { Services: { Icons: PicturesOf("Fire.png", "Alpha.png") } });
    await Click("Pals");
    Assert.deepEqual(Tiles(), [["Zebra, PalC, Fire"], ["apple, PalA, Grass, Fire"]]);
    await Report(reportVisibility, true);
    Assert.deepEqual(Tiles(), [["Zebra, PalC, Fire", ["Fire", 1]], ["apple, PalA, Grass, Fire", ["Fire", 1]]]);
    await Report(reportVisibility, false);
    Assert.deepEqual(Tiles(), [["Zebra, PalC, Fire"], ["apple, PalA, Grass, Fire"]]);
});

await test("a type without a symbol shows nothing, and the tile of an unknown type still says its name", async () => {
    const reportVisibility = AddVisibility();
    DrawMembers("PossiblePalSpawns", FilteredGame);
    await Click("Humans (Aggressive)");
    await Report(reportVisibility, true);
    Assert.deepEqual(Tiles(), [["HumanA"], ["Mia, HumanB9"], ["Mia, HumanB10, Ghost"]]);
});

await test("two symbols stand in the order of the game data", async () => {
    const reportVisibility = AddVisibility();
    DrawMembers("PossiblePalSpawns",
        { ...FilteredGame, ElementTypes: ["Fire", "Leaf"].map(name => ({ Name: name, Icon: `${name}.png` })) });
    await Click("Pals");
    await Report(reportVisibility, true);
    Assert.deepEqual(Tiles()[1], ["apple, PalA, Grass, Fire", ["Grass", 0], ["Fire", 0]]);
});