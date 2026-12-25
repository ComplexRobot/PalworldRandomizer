import Assert from "node:assert/strict";
import { test } from "node:test";
import { CollectErrors } from "../RendererTests/CollectErrors.ts";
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
        DamageOf: () => Assert.fail(),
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

/** Tells the page whether the computer has a network, as a browser does and Node.js does not. */
function SetOnline(isOnline: boolean): void {
    Object.defineProperty(navigator, "onLine", { value: isOnline, configurable: true });
}

/** The errors that an update logs after the failure. */
async function LoggedAfter(failure: Error): Promise<readonly string[]> {
    const errors = CollectErrors();
    await new DotNetUpdate(Folders([], true), Server([], failure), errors.Log).Run();
    return errors.Texts;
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

await test("without a network nothing happens, nothing is said and the look does not count", async () => {
    SetOnline(false);
    const steps: string[] = [];
    const offline = Server(steps, new DotNetSetupError("NoConnection", "planted"));
    await new DotNetUpdate(Folders(steps, true), offline, Assert.ifError).Run();
    Assert.deepEqual(steps, ["ask"]);
});

await test("a server that a computer with a network does not reach is logged with the reason", async () => {
    SetOnline(true);
    Assert.deepEqual(await LoggedAfter(new DotNetSetupError("NoConnection", "planted")),
        ["Error: .NET could not be installed (NoConnection): planted"]);
});

await test("another failure is logged also without a network and does not reach the app", async () => {
    SetOnline(false);
    Assert.deepEqual(await LoggedAfter(new DotNetSetupError("BadAnswer", "planted")),
        ["Error: .NET could not be installed (BadAnswer): planted"]);
});