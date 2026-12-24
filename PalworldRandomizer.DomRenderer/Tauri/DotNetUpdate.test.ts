import Assert from "node:assert/strict";
import { test } from "node:test";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import { DotNetUpdate } from "./DotNetUpdate.ts";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetServer } from "./IDotNetServer.js";

/** A server that offers the patch 11.0.2 and writes each request into the list, or fails with the error. */
function Server(steps: string[], error?: Error): IDotNetServer {
    return {
        /** The one patch, or the error. */
        Newest() {
            steps.push("ask");
            return error === undefined ? Promise.resolve({ Version: "11.0.2", Address: "", Hash: "" })
                : Promise.reject(error);
        },

        /** Brings no file. */
        Load(release) {
            steps.push(`load ${release.Version}`);
            return Promise.resolve([]);
        },
    };
}

/** Folders that lack the patch or not, and write each change into the list. */
function Folders(steps: string[], lacksPatch: boolean, lookedToday = false): IDotNetFolders {
    return {
        Complete: Assert.fail,
        IsDamaged: () => Assert.fail(),
        Lacks: () => Promise.resolve(lacksPatch),
        LookedToday: () => Promise.resolve(lookedToday),

        /** Notes the installation. */
        Add() {
            steps.push("add");
            return Promise.resolve({ Folder: "new", Path: "/data/new", Mark: "/data/new/complete.txt", Version: "" });
        },

        /** Notes the look. */
        NoteLook() {
            steps.push("note");
            return Promise.resolve();
        },
    };
}

await test("a newer patch is installed", async () => {
    const steps: string[] = [];
    await new DotNetUpdate(Folders(steps, true), Server(steps), Assert.ifError).Run();
    Assert.deepEqual(steps, ["ask", "note", "load 11.0.2", "add"]);
});

await test("nothing is loaded without a newer patch", async () => {
    const steps: string[] = [];
    await new DotNetUpdate(Folders(steps, false), Server(steps), Assert.ifError).Run();
    Assert.deepEqual(steps, ["ask", "note"]);
});

await test("the server is asked at most once a day", async () => {
    const steps: string[] = [];
    await new DotNetUpdate(Folders(steps, true, true), Server(steps), Assert.ifError).Run();
    Assert.deepEqual(steps, []);
});

await test("without internet nothing happens, nothing is said and the look does not count", async () => {
    const steps: string[] = [];
    const offline = Server(steps, new DotNetSetupError("NoConnection", "planted"));
    await new DotNetUpdate(Folders(steps, true), offline, Assert.ifError).Run();
    Assert.deepEqual(steps, ["ask"]);
});

await test("another failure is logged and does not reach the app", async () => {
    const logged: string[] = [];
    const broken = Server([], new DotNetSetupError("BadAnswer", "planted"));
    await new DotNetUpdate(Folders([], true), broken, error => {
        logged.push(String(error));
    }).Run();
    Assert.equal(logged.length, 1);
    Assert.match(logged[0] ?? "", /BadAnswer.*planted/);
});