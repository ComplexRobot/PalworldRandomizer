import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import type { GameDataState } from "../Host/GameDataState.js";
import type { IGameLists } from "../Host/IGameLists.js";
import { StartFollowedGame } from "./TestFollowedGame.ts";

/** The last state of a loading that went well, whose lists hold one area with the key. */
function LoadedGame(key: string): GameDataState & { readonly Kind: "Ready" } {
    return {
        Kind: "Ready", GameVersion: "1.0",
        Lists: {
            Areas: [{ Key: key, Name: key, Group: "RandomizeField", Levels: [[1, 2]], Characters: [] }],
            Characters: [], ElementTypes: [], WorkKinds: [], AlphaIcon: null, NightIcon: null,
            Words: new Map(),
        },
    };
}

/** Starts the app with both files of the last session, and returns it with the lists that the settings got so far. */
async function Start() {
    const handed: (IGameLists | null)[] = [];
    const game = await StartFollowedGame({ UseGameLists: lists => handed.push(lists) });
    return { ...game, Handed: handed };
}

await test("the settings get the lists once with the end of the loading, and nothing before", async () => {
    const { Handed: handed, Tell: tell } = await Start();
    tell({ Kind: "Testing" });
    tell({ Kind: "Loading", GameVersion: "1.0" });
    Assert.deepEqual(handed, []);
    const game = LoadedGame("A");
    tell(game);
    Assert.deepEqual(handed, [game.Lists]);
});

await test("the settings get null once the files are tested again, and then the lists of the new game", async () => {
    const { Files: files, Handed: handed, Tell: tell } = await Start();
    const [first, second] = [LoadedGame("A"), LoadedGame("B")];
    tell(first);
    files.Test();
    Assert.deepEqual(handed, [first.Lists, null]);
    await NextTurn();
    tell({ Kind: "Loading", GameVersion: "1.0" });
    tell(second);
    files.Type("Archive", "");
    Assert.deepEqual(handed, [first.Lists, null, second.Lists, null]);
});

await test("a failed loading, refused files and an end of .NET leave the settings without lists", async () => {
    const ends: readonly GameDataState[] = [
        { Kind: "LoadingFailed", GameVersion: "1.0", Error: "planted" },
        { Kind: "Refused", Archive: "Passed", Mappings: "OutOfDate", GameVersion: "1.0", Error: "planted" },
        { Kind: "Stopped" },
        { Kind: "Waiting" },
    ];

    for (const end of ends) {
        const { Handed: handed, Tell: tell } = await Start();
        const game = LoadedGame("A");
        tell(game);
        tell(end);
        Assert.deepEqual(handed, [game.Lists, null], end.Kind);
    }
});