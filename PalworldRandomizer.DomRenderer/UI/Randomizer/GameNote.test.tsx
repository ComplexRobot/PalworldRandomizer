import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { Settle } from "../GameFiles/TestSettle.ts";
import type { GameDataState } from "../Host/GameDataState.js";
import { RandomizerSettingsPage } from "../Pages/RandomizerSettingsPage.tsx";
import { NewServices } from "../Pages/TestServices.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { AddVisibility } from "../Shared/TestVisibility.ts";
import { TowerButtons } from "./TestCategory.tsx";
import { StartFollowedGame } from "./TestFollowedGame.ts";
import { SmallGame } from "./TestGameLists.ts";
import { NewRandomizer } from "./TestRandomizerStore.ts";
import { TellInPage } from "./TestTell.ts";

/** The start of the text of the note while the app loads the files, and while it needs them. */
const [_loading, _missing] = ["The app is loading the game files.", "The app needs the game files"];

/** The text of the button in the note, beside which the buttons of long descriptions show. */
const _openSetup = "Choose game files";

/** The state while .NET loads the game. */
const _loadingState: GameDataState = { Kind: "Loading", GameVersion: "1.0" };

/** The state after the loading ended with an error. */
const _failedState: GameDataState = { Kind: "LoadingFailed", GameVersion: "1.0", Error: "planted" };

/** The state after a test that refused a file. */
const _refusedState: GameDataState =
    { Kind: "Refused", Archive: "Passed", Mappings: "OutOfDate", GameVersion: "1.0", Error: null };

/** The state once the game data is there. */
const _readyState: GameDataState = { Kind: "Ready", GameVersion: "1.0", Lists: SmallGame };

/** The states in which the game data comes without a step of the user. */
const _runningStates: readonly GameDataState[] = [{ Kind: "Waiting" }, { Kind: "Testing" }, _loadingState];

/** The states in which the user has to do something first. */
const _endedStates: readonly GameDataState[] = [
    { Kind: "Stopped" },
    _refusedState,
    _failedState,
];

/** Starts the game files as planned and draws the characters, with what the test then acts on. */
async function Draw(plan: Parameters<typeof StartFollowedGame>[1] = {}) {
    const randomizer = NewRandomizer();
    const { Files: files, Tell: tell } = await StartFollowedGame(randomizer, plan);
    const openSetup = mock.fn();
    render(<RandomizerSettingsPage Category="PossiblePalSpawns" Texts={EnglishTexts} OnOpenSetup={openSetup}
        Services={NewServices({ Randomizer: randomizer, GameFiles: files })} />);
    return { Files: files, OpenSetup: openSetup, Randomizer: randomizer, Tell: TellInPage(tell) };
}

/** The elements with the text of the note, which a screen reader tells when it changes. */
function Notes(): readonly HTMLElement[] {
    return screen.queryAllByText(/^The app .* the game files/, { selector: "[role=status]" });
}

/**
 * Whether the note says that the app loads the files, whether that it needs them, and the texts of the buttons. The
 * buttons of long descriptions go by their names.
 */
function LookOfNote(): readonly [boolean, boolean, readonly string[]] {
    const texts = Notes().map(note => note.textContent);
    return [texts.some(text => text.startsWith(_loading)), texts.some(text => text.startsWith(_missing)),
        screen.queryAllByRole("button").map(button => button.getAttribute("aria-label") ?? button.textContent)];
}

/** Requires the note to say that the app loads the files, without a button. */
function RequireLoading(state: string): void {
    Assert.deepEqual(LookOfNote(), [true, false, TowerButtons], state);
}

/** Requires the note to say that the app needs the files, with the button. */
function RequireMissing(state: string): void {
    Assert.deepEqual(LookOfNote(), [false, true, [_openSetup, ...TowerButtons]], state);
}

AddLayout();
AddVisibility();
afterEach(cleanup);

await test("the note says that the app is loading the files from the first look until the lists arrive", async () => {
    const { Tell: tell } = await Draw();
    RequireLoading("before the first state");
    _runningStates.forEach(state => {
        tell(state);
        RequireLoading(state.Kind);
    });
    tell(_readyState);
    Assert.equal(Notes().length, 0);
    Assert.ok(screen.getByRole("searchbox"));
});

await test("the note leads to Setup after a test or a loading that ended without a game", async () => {
    const { OpenSetup: openSetup, Tell: tell } = await Draw();
    _endedStates.forEach(state => {
        tell({ Kind: "Testing" });
        RequireLoading(state.Kind);
        tell(state);
        RequireMissing(state.Kind);
    });
    await userEvent.click(screen.getByRole("button", { name: _openSetup }));
    Assert.equal(openSetup.mock.callCount(), 1);
});

await test("refused files after a loaded game drop its lists and bring the note back", async () => {
    const { Randomizer: randomizer, Tell: tell } = await Draw();
    tell(_readyState);
    Assert.deepEqual([Notes().length, randomizer.Lists.getState()], [0, SmallGame]);
    tell(_refusedState);
    RequireMissing("after the refusal");
    Assert.deepEqual([randomizer.Lists.getState(), randomizer.Members.getState()], [null, null]);
});

await test("another test of the files shows that the app is loading them again", async () => {
    const { Files: files, Tell: tell } = await Draw();
    tell(_failedState);
    act(() => {
        files.Test();
    });
    RequireLoading("while the app looks at the files");
    await Settle();
    RequireLoading("once the test has begun");
});

await test("the note leads to Setup while a file is missing, needs a permission or cannot be tested", async () => {
    await Draw({ Files: { ReadKept: () => Promise.resolve(null) } });
    RequireMissing("without files");
    cleanup();
    await Draw({ Files: { ReadKept: name => Promise.resolve(name === "Archive" ? { Text: name } : null) } });
    RequireMissing("with one file");
    cleanup();
    await Draw({ Files: { Check: () => Promise.resolve("NeedsPermission") } });
    RequireMissing("without the permission");
    cleanup();
    await Draw({ LacksGameData: true });
    RequireMissing("without a test");
});

await test("a screen reader hears each change of the note once, because the text stays in its element", async () => {
    const { Tell: tell } = await Draw();
    const [note] = Notes();
    Assert.ok(note);
    const texts: (string | null)[] = [];
    const observer = new MutationObserver(() => {
        texts.push(note.textContent);
    });
    observer.observe(note, { characterData: true, childList: true, subtree: true });

    for (const state of [..._runningStates, ..._endedStates]) {
        tell(state);
        await Settle();
        Assert.ok(Notes().includes(note), state.Kind);
    }

    observer.disconnect();
    Assert.equal(texts.length, 1);
    Assert.ok(texts[0]?.startsWith(_missing));
});

await test("the switch of a group works while the app loads the files", async () => {
    const { Randomizer: randomizer, Tell: tell } = await Draw();
    tell(_loadingState);
    await userEvent.click(screen.getByRole("checkbox", { name: "Pals" }));
    Assert.equal(randomizer.State.getState().Values.SpawnPals, false);
});