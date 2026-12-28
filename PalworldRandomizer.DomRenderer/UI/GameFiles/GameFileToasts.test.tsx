import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { GameDataState } from "../Host/GameDataState.js";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { SmallGame } from "../Randomizer/TestGameLists.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { CloseToast, Marked, Status, TabTitles, ToastText, ToastTitles, TypePath, Warning } from "./TestBoxes.ts";
import { Settle } from "./TestSettle.ts";
import { StartApp } from "./TestStart.tsx";

/** The started app of a test. */
type StartedApp = Awaited<ReturnType<typeof StartApp>>;

/** The state of a loading that began. */
const _loading: GameDataState = { Kind: "Loading", GameVersion: "1.1" };

/** The state of a test for which the mapping file is too old. */
const _outOfDate: GameDataState = {
    Kind: "Refused", Archive: "Passed", Mappings: "OutOfDate", GameVersion: "1.1", Error: "old",
};

/** Starts the app and types a path into each box, which causes a test. */
async function StartTest(): Promise<StartedApp> {
    const app = await StartApp();
    await TypePath("Archive", "/a.pak");
    await TypePath("Mappings", "/m.usmap");
    return app;
}

/** Starts the app with both files of the last session, which loaded the version of the game or none. */
function StartWithKept(gameVersion: string): Promise<StartedApp> {
    return StartApp({ GameVersion: gameVersion, Files: { ReadKept: name => Promise.resolve({ Text: name }) } });
}

/** Clicks the button that tests the files in the boxes again. */
async function TestAgain(): Promise<void> {
    await userEvent.click(screen.getByRole("button", { name: "Test again" }));
    await Settle();
}

/** The New tab button. */
function Plus(): HTMLElement {
    return screen.getByRole("button", { name: "New tab" });
}

/** Whether the New tab button is highlighted. */
function IsPlusNext(): boolean {
    return Plus().dataset.next === "true";
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("files that the user chose pass with a toast and highlight the New tab button until its click", async () => {
    const { Tell: tell, Settings: settings } = await StartTest();
    tell({ Kind: "Testing" });
    Assert.deepEqual([IsPlusNext(), ...ToastTitles()], [false]);
    tell(_loading);
    Assert.deepEqual([IsPlusNext(), ...ToastTitles()], [true, "The game files work"]);
    Assert.equal(ToastText("The game files work"), "Both files passed the test. Open a new tab to go on.");
    tell({ Kind: "Ready", GameVersion: "1.1", Lists: SmallGame });
    Assert.match(Status() ?? "", /the game data is loaded\. The game has the version 1\.1\./);
    Assert.equal(settings.State.getState().GameVersion, "1.1");
    Assert.equal(IsPlusNext(), true);
    await userEvent.click(Plus());
    Assert.deepEqual([IsPlusNext(), ...TabTitles()], [false, "Settings", "New Tab*"]);
});

await test("another test of files that passed highlights nothing, and a failure ends the highlight", async () => {
    const { Tell: tell, Requests: requests, Tabs: tabs } = await StartTest();
    tell(_loading);
    await TestAgain();
    Assert.deepEqual(requests.map(request => request.IsEnded), [true, false]);
    tell({ Kind: "Refused", Archive: "Unreadable", Mappings: "NotTested", GameVersion: null, Error: "short" });
    Assert.equal(IsPlusNext(), false);
    tell(_loading);
    tell({ Kind: "Ready", GameVersion: "1.1", Lists: SmallGame });
    await userEvent.click(Plus());
    act(() => {
        tabs.SelectAt(0);
    });
    await TestAgain();
    tell(_loading);
    Assert.deepEqual([IsPlusNext(), ...ToastTitles()], [false, "The game files work"]);
    Assert.equal(ToastText("The game files work"), "Both files passed the test.");
});

await test("the toast of a failed test and Setup say which file failed, and the log gets the error", async () => {
    const { Tell: tell, Errors: errors } = await StartTest();
    tell({ Kind: "Refused", Archive: "Passed", Mappings: "Unreadable", GameVersion: "1.1", Error: "damaged" });
    const text = "Pal-Windows.pak works.\n"
        + "Mappings.usmap is damaged or no mapping file. Download it again, or choose another file.";
    Assert.deepEqual(ToastTitles(), ["The game files did not pass the test"]);
    Assert.equal(ToastText("The game files did not pass the test"), text);
    Assert.equal(Status(), text);
    Assert.deepEqual(errors, ["damaged"]);
    tell({ Kind: "Refused", Archive: "Unopened", Mappings: "Passed", GameVersion: null, Error: null });
    Assert.deepEqual(errors, ["damaged"]);
    Assert.match(Warning("Archive") ?? "", /not allowed to read Pal-Windows\.pak/);
    Assert.deepEqual(Marked("data-needed"), []);
});

await test("a start tells of a new game version and an old mapping file at once, and of nothing else", async () => {
    const { Tell: tell, Requests: requests } = await StartWithKept("1.0");
    Assert.deepEqual(requests.map(request => request.SavedGameVersion), ["1.0"]);
    tell(_outOfDate);
    Assert.deepEqual(ToastTitles(), ["Mappings.usmap looks out of date", "The game has a new version"]);
    Assert.match(ToastText("The game has a new version") ?? "", /version 1\.1/);
    cleanup();

    for (const version of ["1.1", ""]) {
        const { Tell: tellAgain } = await StartWithKept(version);
        tellAgain(_loading);
        tellAgain({ Kind: "Ready", GameVersion: "1.1", Lists: SmallGame });
        Assert.deepEqual([IsPlusNext(), ...TabTitles(), ...ToastTitles()], [false, "New Tab*"]);
        cleanup();
    }
});

await test("a file that .NET cannot open at a start counts as one that the app needs", async () => {
    const { Tell: tell } = await StartWithKept("1.1");
    tell({ Kind: "Refused", Archive: "Unopened", Mappings: "Passed", GameVersion: null, Error: "gone" });
    Assert.deepEqual([...TabTitles(), ...ToastTitles()], ["Settings*", "Pal-Windows.pak cannot be opened"]);
    Assert.deepEqual(Marked("data-needed"), ["Archive"]);
});

await test("a failed loading takes the place of the toast about the test, and its cause goes to the log", async () => {
    const { Tell: tell, Errors: errors, Settings: settings } = await StartTest();
    tell(_loading);
    tell({ Kind: "LoadingFailed", GameVersion: "1.1", Error: "planted" });
    Assert.deepEqual([IsPlusNext(), ...ToastTitles()], [false, "The game data could not be loaded"]);
    Assert.deepEqual(errors, ["planted"]);
    Assert.equal(settings.State.getState().GameVersion, "");
});

await test("Setup no longer waits for .NET once .NET failed, and goes on when it runs after all", async () => {
    const { Tell: tell } = await StartTest();
    const lines = (["Waiting", "Stopped", "Waiting", "Testing"] as const).map(kind => {
        tell({ Kind: kind });
        return Status();
    });
    const waiting = "Waiting for .NET, which tests the files.";
    const stopped = "The files cannot be tested, because .NET does not run.";
    Assert.deepEqual(lines, [waiting, stopped, waiting, "Testing the files."]);
    Assert.deepEqual(ToastTitles(), []);
});

await test("a toast tells of a new game version once, and stays in later tests until the user closes it", async () => {
    const { Tell: tell, Tabs: tabs } = await StartWithKept("1.0");
    const title = "The game has a new version";
    act(() => {
        tabs.OpenSettings();
    });
    tell(_outOfDate);
    Assert.equal(ToastText(title), "The game now has the version 1.1. A new version can need a new Mappings.usmap.");
    await TestAgain();
    Assert.deepEqual(ToastTitles(), [title]);
    tell(_loading);
    Assert.deepEqual(ToastTitles(), [title, "The game files work"]);
    Assert.equal(ToastText(title), "The game now has the version 1.1.");
    await CloseToast(title);
    await TestAgain();
    tell(_outOfDate);
    tell(_loading);
    Assert.deepEqual(ToastTitles(), ["The game files work"]);
    await TestAgain();
    tell({ Kind: "Loading", GameVersion: "1.2" });
    Assert.equal(ToastText(title), "The game now has the version 1.2.");
});