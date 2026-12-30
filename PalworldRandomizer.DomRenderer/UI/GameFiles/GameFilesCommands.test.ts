import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import type { IGameFiles } from "../Host/IGameFiles.js";
import { TestGameData, TestGameFiles } from "../Host/TestHost.ts";
import { NewSettings } from "../Settings/TestSettings.ts";
import { GameFilesCommands } from "./GameFilesCommands.ts";

/** Throws the error, which the test does not expect. */
function Fail(error: unknown): void {
    throw new Error("The game files reported an error.", { cause: error });
}

await test("no test begins before the user sees the page, and one begins then", async () => {
    const data = TestGameData();
    const host = TestGameFiles({ ReadKept: name => Promise.resolve({ Text: name }) });
    const files = new GameFilesCommands(host, data, NewSettings("en"), { Log: Fail, Show: Fail });
    files.Start();
    await NextTurn();
    Assert.equal(data.Requests.length, 0);
    files.ShowPage();
    Assert.equal(data.Requests.length, 1);
    Assert.equal(files.State.getState().Test?.IsAsked, false);
});

await test("a start keeps no file anew, and for each name the host keeps one file after the other", async () => {
    const order: string[] = [];
    const answers = [Promise.withResolvers<boolean>(), Promise.withResolvers<boolean>()] as const;
    const host = TestGameFiles({
        /** Notes the file, and answers for the first and the second one when the test says so. */
        Keep(name, file) {
            order.push(`${name} ${file?.Text ?? "none"}`);
            return answers[order.length - 1]?.promise ?? Promise.resolve(true);
        },
    });
    const files = new GameFilesCommands(host, null, NewSettings("en"), { Log: Fail, Show: Fail });
    files.Start();
    await NextTurn();
    Assert.deepEqual(order, []);
    files.Type("Archive", "/first.pak");
    files.Type("Archive", "/second.pak");
    await NextTurn();
    Assert.deepEqual(order, ["Archive /first.pak"]);
    answers[0].resolve(false);
    await NextTurn();
    Assert.deepEqual(order, ["Archive /first.pak", "Archive /second.pak"]);
    Assert.equal(files.State.getState().Boxes.Archive.IsKept, true);
    answers[1].resolve(false);
    await NextTurn();
    Assert.equal(files.State.getState().Boxes.Archive.IsKept, false);
});

await test("the error log tells once for each file that the browser could not keep it", async () => {
    const logged: unknown[] = [];
    const host = TestGameFiles({ Keep: name => Promise.reject(new Error(`no room for ${name}`)) });
    const files = new GameFilesCommands(host, null, NewSettings("en"),
        { Log: error => logged.push(error), Show: Fail });
    files.Type("Archive", "/a.pak");
    files.Type("Mappings", "/a.usmap");
    await NextTurn();
    Assert.deepEqual(logged.map(String), ["Error: no room for Archive", "Error: no room for Mappings"]);
    const { Archive: archive, Mappings: mappings } = files.State.getState().Boxes;
    Assert.deepEqual([archive.IsKept, mappings.IsKept], [false, false]);
});

await test("a dialog that cannot open is an error that the user sees", async () => {
    const shown: unknown[] = [];
    const host = TestGameFiles({ Choose: () => Promise.reject(new Error("no dialog")) });
    const files = new GameFilesCommands(host, null, NewSettings("en"),
        { Log: Fail, Show: error => shown.push(error) });
    files.Choose("Archive", false);
    await NextTurn();
    Assert.deepEqual(shown.map(String), ["Error: no dialog"]);
});

await test("the error of a file that cannot be opened is logged once until the file opens or has another", async () => {
    const logged: unknown[] = [];
    const answers: (() => ReturnType<IGameFiles["Check"]>)[] = [
        () => Promise.resolve({ Obstacle: "Changed", Error: new Error("first") }),
        () => Promise.reject(new Error("first")),
        () => Promise.reject(new Error("second")),
        () => Promise.resolve("Missing"),
        () => Promise.reject(new Error("second")),
    ];
    const host = TestGameFiles({
        ReadKept: name => Promise.resolve(name === "Archive" ? { Text: "/a.pak" } : null),
        Check: () => answers.shift()?.() ?? Promise.resolve(null),
    });
    const files = new GameFilesCommands(host, null, NewSettings("en"),
        { Log: error => logged.push(error), Show: Fail });
    files.Start();
    await NextTurn();
    const problems = [files.State.getState().Boxes.Archive.Problem];

    while (answers.length > 0) {
        files.Test();
        await NextTurn();
        problems.push(files.State.getState().Boxes.Archive.Problem);
    }

    Assert.deepEqual(problems, ["Changed", "Unopened", "Unopened", "Missing", "Unopened"]);
    Assert.deepEqual(logged.map(String), ["Error: first", "Error: second", "Error: second"]);
});