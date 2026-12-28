import Assert from "node:assert/strict";
import { test } from "node:test";
import { act, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { Settle } from "./GameFiles/TestSettle.ts";
import type { GameDataState } from "./Host/GameDataState.js";
import { TestGameData, TestGameFiles, TestHost } from "./Host/TestHost.ts";
import { CategoryButton } from "./Pages/TestCategories.tsx";
import { AddPopovers } from "./PopUps/TestPopovers.ts";
import { SmallGame } from "./Randomizer/TestGameLists.ts";
import { MemoryStorage } from "./Settings/TestSettings.ts";
import { AddLayout } from "./Shared/TestLayout.ts";
import { AddPageElements } from "./Shared/TestPage.ts";
import { StartUI } from "./StartUI.tsx";

/** Settings with all cages off but one, which the made-up game lacks. */
const _saved = JSON.stringify({
    AutoRestore: true, Values: { RandomizeCages: false }, ChangedMembers: { RandomizeCages: ["Cage:Gone"] },
});

await test("the settings follow the lists of the loaded game until the files are tested again", async () => {
    AddLayout();
    AddPopovers();
    AddPageElements();
    const data = TestGameData();
    const files = TestGameFiles({ ReadKept: name => Promise.resolve({ Text: name }) });
    await act(() => StartUI(TestHost({
        GameFiles: files, GameData: data, RandomizerSettings: MemoryStorage([_saved]),
    })));
    await Settle();
    await userEvent.click(screen.getByRole("button", { name: "Pal Spawn Randomizer Settings" }));
    await userEvent.click(CategoryButton("Spawn Group Settings"));

    /** Whether the setting that needs a cage can be used once .NET told the state. */
    function IsUsableAfter(state: GameDataState): boolean {
        act(() => {
            data.Requests.at(-1)?.Tell(state);
        });
        return screen.getByRole("spinbutton", { name: "Max Cage Rarity" }).matches(":enabled");
    }

    Assert.equal(data.Requests.length, 1);
    Assert.equal(IsUsableAfter({ Kind: "Loading", GameVersion: "1.0" }), true);
    Assert.equal(IsUsableAfter({ Kind: "Ready", GameVersion: "1.0", Lists: SmallGame }), false);
    Assert.equal(IsUsableAfter({ Kind: "Testing" }), true);
});