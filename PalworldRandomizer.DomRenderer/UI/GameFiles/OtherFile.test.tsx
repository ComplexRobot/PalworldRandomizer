import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup } from "@testing-library/react";
import type { GameFileObstacle } from "../Host/GameFileObstacle.js";
import type { IGameFile } from "../Host/IGameFile.js";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { SmallGame } from "../Randomizer/TestGameLists.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { Status, TextBox, ToastTitles, TypePath, Warning } from "./TestBoxes.ts";
import { Settle } from "./TestSettle.ts";
import { StartApp } from "./TestStart.tsx";

/** What Setup says while each box holds a file and the app cannot open one of them. */
const _testAgain = "Choose Test again once both files can be opened.";

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("a choice tests nothing when the file in the other box has changed since the last look", async () => {
    let obstacle: GameFileObstacle | null = null;
    const { Requests: requests, Tell: tell } = await StartApp({
        Files: { Check: file => Promise.resolve(file.Text === "/a.pak" ? obstacle : null) },
    });
    await TypePath("Archive", "/a.pak");
    await TypePath("Mappings", "/m.usmap");
    tell({ Kind: "Loading", GameVersion: "1.0" });
    tell({ Kind: "Ready", GameVersion: "1.0", Lists: SmallGame });
    obstacle = "Changed";
    await TypePath("Mappings", "/new.usmap");
    Assert.deepEqual(requests.map(request => request.IsEnded), [true]);
    Assert.match(Warning("Archive") ?? "", /^Pal-Windows\.pak has changed/);
    Assert.deepEqual([Status(), ...ToastTitles()], [_testAgain]);
});

await test("a choice begins the test when the file in the other box is back at its place", async () => {
    let obstacle: GameFileObstacle | null = "Missing";
    const { Requests: requests } = await StartApp({
        Files: { Check: file => Promise.resolve(file.Text === "/a.pak" ? obstacle : null) },
    });
    await TypePath("Archive", "/a.pak");
    Assert.equal(Status(), "The test starts once the app can open both files.");
    await TypePath("Mappings", "/m.usmap");
    Assert.deepEqual([requests.length, Status()], [0, _testAgain]);
    obstacle = null;
    await TypePath("Mappings", "/new.usmap");
    Assert.deepEqual(requests.map(request => [request.Files.Archive.Text, request.Files.Mappings.Text]),
        [["/a.pak", "/new.usmap"]]);
    Assert.deepEqual([Warning("Archive"), Status()], [null, "Testing the files."]);
});

await test("a choice does not lose the other file while the app still brings it back", async () => {
    const { promise: kept, resolve: bringBack } = Promise.withResolvers<IGameFile | null>();
    const { Requests: requests, Tabs: tabs } = await StartApp({
        Files: { ReadKept: name => name === "Archive" ? kept : Promise.resolve({ Text: "/old.usmap" }) },
    });
    act(() => {
        tabs.OpenSettings();
    });
    await TypePath("Mappings", "/m.usmap");
    Assert.equal(Warning("Archive"), null);
    bringBack({ Text: "/kept.pak" });
    await Settle();
    Assert.equal(TextBox("Archive").value, "/kept.pak");
    Assert.equal(requests.length, 1);
});