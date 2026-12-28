import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { GameFilesCommands } from "../GameFiles/GameFilesCommands.ts";
import type { GameDataState } from "../Host/GameDataState.js";
import { TestGameData, TestGameFiles, TestHost } from "../Host/TestHost.ts";
import { SmallGame } from "../Randomizer/TestGameLists.ts";
import { NewSettings } from "../Settings/TestSettings.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import { StartIcons } from "./StartIcons.ts";
import { TestIconFiles } from "./TestIconFiles.ts";

/** The name of an icon. */
const _pal = "PalIcon/Pal.png";

/** The version of the game. */
const _version = "1.2.3";

/** A point in the window. */
const _place: IPoint = { Left: 0, Top: 0 };

/** Each state of the work of .NET on the game files, with whether the app then reads the icons anew. */
const _states: readonly (readonly [GameDataState, boolean])[] = [
    [{ Kind: "Waiting" }, false],
    [{ Kind: "Testing" }, false],
    [{ Kind: "Loading", GameVersion: _version }, false],
    [{ Kind: "Ready", GameVersion: _version, Lists: SmallGame }, true],
    [{ Kind: "LoadingFailed", GameVersion: _version, Error: "planted" }, true],
    [{ Kind: "Refused", Archive: "Unreadable", Mappings: "NotTested", GameVersion: null, Error: null }, true],
    [{ Kind: "Stopped" }, true],
];

await test("the app reads the icons anew after .NET ended its work, and after no other change", async () => {
    const icons = new TestIconFiles({ [_pal]: "pal" });
    const data = TestGameData();
    const host = TestHost({ Icons: icons });
    const files = new GameFilesCommands(TestGameFiles({ ReadKept: name => Promise.resolve({ Text: name }) }), data,
        NewSettings("en"), { Log: () => undefined, Show: Assert.ifError });
    StartIcons(host, files).Follow(_pal, () => undefined);
    files.Start();
    await NextTurn();
    files.ShowPage();
    const [request] = data.Requests;
    Assert.ok(request);

    for (const [state, isRead] of _states) {
        const before = icons.Asked.length;
        request.Tell(state);
        files.TakeDrag({ Kind: "Over", Place: _place }, "Archive");
        files.TakeDrag({ Kind: "Left" }, null);
        Assert.equal(icons.Asked.length - before, isRead ? 1 : 0, state.Kind);
    }
});

await test("the host gets the error of an icon that it cannot read", async () => {
    const reported: string[] = [];
    const host = TestHost({
        Icons: new TestIconFiles({ [_pal]: new Error("planted") }), ReportError: text => reported.push(text),
    });
    StartIcons(host, null).Follow(_pal, () => undefined);
    await NextTurn();
    Assert.equal(reported.length, 1);
    Assert.match(reported[0] ?? "", /^Error: planted/);
});