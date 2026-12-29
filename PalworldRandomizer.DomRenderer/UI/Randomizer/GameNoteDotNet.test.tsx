import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen } from "@testing-library/react";
import { TestDotNetSetup } from "../DotNet/TestDotNetSetup.ts";
import type { DotNetState } from "../Host/DotNetState.js";
import type { GameDataState } from "../Host/GameDataState.js";
import type { IGameFiles } from "../Host/IGameFiles.js";
import { DrawPage } from "../Pages/TestCategories.tsx";
import { NewServices } from "../Pages/TestServices.ts";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { Click } from "../Shared/TestClicks.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import { StartFollowedGame } from "./TestFollowedGame.ts";
import { SmallGame } from "./TestGameLists.ts";
import { NewRandomizer } from "./TestRandomizerStore.ts";
import { TellInPage } from "./TestTell.ts";

/** The text of the note while the app loads the files, when it has no button. */
const _loading = ["The app is loading the game files. The lists of the groups show once it is done.", null] as const;

/** The text of the note and that of its button while the app needs the files. */
const _missing = [
    "The app needs the game files to show the single areas of each group.", "Choose game files",
] as const;

/** The text of the note and that of its button while the app needs .NET. */
const _withoutDotNet = [
    "The app cannot load the game files, because .NET could not be installed. Try again on Setup.", "Open Setup",
] as const;

/** The state after an installation failed. */
const _failed: DotNetState = { Kind: "Failed", Reason: "NoConnection" };

/**
 * What the note says for each state of the installation, or null for a host without one, together with the state of the
 * test, or null before the first one.
 */
const _looks: readonly (readonly [DotNetState | null, GameDataState | null, readonly [string, string | null]])[] = [
    [null, { Kind: "Waiting" }, _loading],
    [{ Kind: "Installing", Percent: null }, null, _loading],
    [{ Kind: "Installing", Percent: 40 }, { Kind: "Waiting" }, _loading],
    [{ Kind: "Installed" }, { Kind: "Waiting" }, _loading],
    [{ Kind: "Installed" }, { Kind: "Testing" }, _loading],
    [_failed, null, _withoutDotNet],
    [_failed, { Kind: "Waiting" }, _withoutDotNet],
    [{ Kind: "ProgramFailed" }, { Kind: "Stopped" }, _missing],
];

/** Starts the game files with the changes of their host, and draws the areas. Returns what the test then acts on. */
async function Draw(changes: Partial<IGameFiles> = {}) {
    const randomizer = NewRandomizer();
    const dotNet = new TestDotNetSetup();
    const { Files: files, Tell: tell } = await StartFollowedGame(randomizer, { Files: changes });
    const { Tabs: tabs } = DrawPage("RandomizerSettings",
        NewServices({ Randomizer: randomizer, GameFiles: files, DotNet: dotNet }));
    return { DotNet: dotNet, Tabs: tabs, Tell: TellInPage(tell) };
}

/** The text of the note that shows, and that of its button, or null without one. */
function Note(): readonly [string | null, string | null] {
    const note = screen.getAllByRole("status").find(({ parentElement: parent }) => parent?.className === "game-note");
    Assert.ok(note);
    return [note.textContent, note.parentElement?.querySelector("button")?.textContent ?? null];
}

AddLayout();
AddPopovers();
AddVisibility();
afterEach(cleanup);

await test("the note says that .NET is missing only once its installation failed", async () => {
    for (const [installation, state, look] of _looks) {
        const { DotNet: dotNet, Tell: tell } = await Draw();

        if (installation !== null) {
            dotNet.Change(installation);
        }

        if (state !== null) {
            tell(state);
        }

        Assert.deepEqual(Note(), look, `${installation?.Kind ?? "none"}, ${state?.Kind ?? "none"}`);
        cleanup();
    }
});

await test("the note asks for a missing file also while .NET could not be installed", async () => {
    const { DotNet: dotNet } = await Draw({ ReadKept: () => Promise.resolve(null) });
    dotNet.Change(_failed);
    Assert.deepEqual(Note(), _missing);
});

await test("the note leads to another try on Setup, after which the lists of the loaded game show", async () => {
    const { DotNet: dotNet, Tabs: tabs, Tell: tell } = await Draw();
    tell({ Kind: "Waiting" });
    dotNet.Change(_failed);
    await Click("Open Setup");
    await Click("Try again");
    Assert.equal(dotNet.Retries, 1);
    dotNet.Change({ Kind: "Installing", Percent: null });
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.deepEqual(Note(), _loading);
    dotNet.Change({ Kind: "Installed" });
    tell({ Kind: "Ready", GameVersion: "1.0", Lists: SmallGame });
    Assert.ok(screen.getByRole("searchbox"));
});