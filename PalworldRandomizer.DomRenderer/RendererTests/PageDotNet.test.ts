import Assert from "node:assert/strict";
import { EventEmitter, once } from "node:events";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { BrowserFile } from "../Browser/BrowserFile.ts";
import type { ICallableRuntime } from "../Browser/ICallableRuntime.js";
import type { IGameDataExports } from "../Browser/IGameDataExports.js";
import { PageDotNet } from "../Browser/PageDotNet.ts";
import type { DotNetStartState } from "../UI/Host/DotNetStartState.js";
import type { GameDataState } from "../UI/Host/GameDataState.js";
import type { GameFilePair } from "../UI/Host/GameFilePair.js";
import { ToastCommands } from "../UI/Toasts/ToastCommands.ts";
import { UnreadableError } from "./UnreadableError.ts";

/** The game version in the messages of .NET. */
const _version = "1.2.3.4";

/** The text of the toast about the end of .NET. */
const _endText = "The work has stopped.";

/** The most milliseconds that a test waits for something to come about. */
const _mostMilliseconds = 10_000;

/** The name of the event of a new entry in the error log. */
const _logged = "Logged";

/** Both files of a request. */
const _files: GameFilePair = {
    Archive: new BrowserFile("Pal-Windows.pak", new File(["archive"], "Pal-Windows.pak")),
    Mappings: new BrowserFile("Mappings.usmap", new File(["mappings"], "Mappings.usmap")),
};

/** The calls of a program that tells at once that the game data is loaded, and what came in. */
function NewCalls(): readonly [IGameDataExports, string[]] {
    const came: string[] = [];
    let tellPage: ((state: string) => void) | null = null;
    return [{
        /** Keeps the function. */
        Listen(tell) {
            came.push("Listen");
            tellPage = tell;
            return Promise.resolve();
        },

        /** Notes what the files hold. */
        async Load(request, savedGameVersion, files) {
            const contents = await Promise.all([files.Archive.text(), files.Mappings.text()]);
            came.push(`Load ${contents.join(" ")} ${savedGameVersion}`);
            tellPage?.(JSON.stringify({ Kind: "Ready", Request: request, GameVersion: _version }));
        },

        /** Fails at once, as each call does after the end of .NET. */
        Stop() {
            throw new Error("planted");
        },
    }, came];
}

/** What came about in the page, each by its name, for a test that waits for it. */
class Events {
    /** Tells each name. */
    private readonly _emitter = new EventEmitter();

    /** The names so far. */
    private readonly _names = new Set<string>();

    /** Tells that the event of the name came about. */
    public Tell(name: string): void {
        this._names.add(name);
        this._emitter.emit(name);
    }

    /** Waits until the event of the name has come about, and fails when it does not in time. */
    public async Wait(name: string): Promise<void> {
        if (!this._names.has(name)) {
            await once(this._emitter, name, { signal: AbortSignal.timeout(_mostMilliseconds) });
        }
    }
}

/** The .NET of a page, the runtime under it, and what each of them told. */
function NewDotNet() {
    const main = Promise.withResolvers<number>();
    const [calls, came] = NewCalls();
    const log: string[] = [];
    const starts: DotNetStartState[] = [];
    const states: GameDataState[] = [];
    const events = new Events();
    const dotNet = new PageDotNet({
        /** Keeps the entry. */
        Add(text) {
            log.push(text);
            events.Tell(_logged);
        },
    });
    dotNet.Start.Watch(state => starts.push(state));
    const runtime: ICallableRuntime = {
        runMain: () => main.promise,
        getConfig: () => ({ mainAssemblyName: "Program" }),

        /** Offers the calls. */
        getAssemblyExports(name) {
            came.push(name);
            return Promise.resolve({ PalworldRandomizer: { Browser: { GameDataCalls: calls } } });
        },
    };
    return {
        DotNet: dotNet, Runtime: runtime, EndMain: main.resolve, Calls: came, Log: log, Starts: starts, States: states,
        Toasts: new ToastCommands(),

        /** Waits for an entry in the error log or for a state of a request by its kind. */
        Wait: (name: string) => events.Wait(name),

        /** Asks for the game data of the files. */
        Load: (files = _files) => dotNet.GameData.Load(files, "1.0", state => {
            states.push(state);
            events.Tell(state.Kind);
        }),
    };
}

/** The texts of the toasts that show. */
function ShownTexts(toasts: ToastCommands): readonly string[] {
    return toasts.State.getState().Toasts.map(toast => toast.Text({ DotNetEndedText: _endText }));
}

await test("the files wait until the entry point of .NET has ended, and then load with their contents", async () => {
    const page = NewDotNet();
    page.Load();
    const connected = page.DotNet.Connect(page.Runtime, page.Toasts);
    await NextTurn();
    Assert.deepEqual([page.Calls, page.States, page.Starts], [[], [{ Kind: "Waiting" }], [{ Kind: "Starting" }]]);
    page.EndMain(0);
    await connected;
    await page.Wait("Ready");
    Assert.deepEqual(page.Calls, ["Program", "Listen", "Load archive mappings 1.0"]);
    Assert.deepEqual(page.States.at(-1), { Kind: "Ready", GameVersion: _version });
    Assert.deepEqual(page.Starts.at(-1), { Kind: "Running" });
    Assert.deepEqual([page.Log, ShownTexts(page.Toasts)], [[], []]);
});

await test("a failed start stops the files, which go on when .NET runs after all", async () => {
    const page = NewDotNet();
    page.Load();
    page.DotNet.Fail(new Error("Out of memory"));
    Assert.deepEqual(page.States.at(-1), { Kind: "Stopped" });
    Assert.deepEqual(page.Starts.at(-1), { Kind: "Failed", Reason: "NoMemory" });
    Assert.match(page.Log.join(), /Out of memory/);
    page.EndMain(0);
    await page.DotNet.Connect(page.Runtime, page.Toasts);
    await page.Wait("Ready");
    Assert.deepEqual(page.States.at(-1), { Kind: "Ready", GameVersion: _version });
});

await test("an error of C# whose stack .NET refuses fails the start and stands in the log", () => {
    const page = NewDotNet();
    page.Load();
    page.DotNet.Fail(UnreadableError("planted", new Error("refused")));
    Assert.deepEqual(page.States.at(-1), { Kind: "Stopped" });
    Assert.deepEqual(page.Starts.at(-1), { Kind: "Failed", Reason: "NotStarted" });
    Assert.equal(page.Log.length, 1);
    Assert.match(page.Log.join(), /planted/);
});

await test("an end of .NET before its entry point has ended fails the start", async () => {
    const page = NewDotNet();
    page.Load();
    const connected = page.DotNet.Connect(page.Runtime, page.Toasts);
    page.DotNet.End(new Error("planted"));
    Assert.deepEqual(page.States.at(-1), { Kind: "Stopped" });
    Assert.deepEqual(page.Starts.at(-1), { Kind: "Failed", Reason: "NotStarted" });
    Assert.deepEqual(ShownTexts(page.Toasts), []);
    page.EndMain(0);
    await connected;
});

await test("an end of .NET before it is created fails the start at once, and the cause then gives the advice", () => {
    const page = NewDotNet();
    page.Load();
    page.DotNet.End(new Error("the exit code 1"));
    Assert.deepEqual(page.States.at(-1), { Kind: "Stopped" });
    Assert.deepEqual(page.Starts.at(-1), { Kind: "Failed", Reason: "NotStarted" });
    page.DotNet.Fail(new Error("download 'planted' failed"));
    Assert.deepEqual(page.Starts.at(-1), { Kind: "Failed", Reason: "NotLoaded" });
    Assert.match(page.Log.join(), /the exit code 1.*download 'planted' failed/s);
});

await test("the end of a running .NET stops the files, and gets one toast and one entry in the log", async () => {
    const page = NewDotNet();
    page.EndMain(0);
    await page.DotNet.Connect(page.Runtime, page.Toasts);
    page.Load();
    await page.Wait("Ready");
    page.DotNet.End(new Error("first"));
    page.DotNet.End(new Error("second"));
    Assert.deepEqual(page.States.at(-1), { Kind: "Stopped" });
    Assert.deepEqual(ShownTexts(page.Toasts), [_endText]);
    Assert.equal(page.Log.length, 1);
    Assert.match(page.Log.join(), /first/);
});

await test("a call that throws at once goes to the log", async () => {
    const page = NewDotNet();
    page.EndMain(0);
    await page.DotNet.Connect(page.Runtime, page.Toasts);
    page.Load()();
    await page.Wait(_logged);
    Assert.match(page.Log.join(), /planted/);
});

await test("a file that is none of the browser is not opened, and a browser without .NET stops the files", async () => {
    const page = NewDotNet();
    page.DotNet.Miss();
    page.Load();
    Assert.deepEqual(page.States, [{ Kind: "Stopped" }]);
    page.EndMain(0);
    await page.DotNet.Connect(page.Runtime, page.Toasts);
    page.Load({ ..._files, Archive: { Text: "other" } });
    await page.Wait("Refused");
    Assert.deepEqual(page.States.at(-1),
        { Kind: "Refused", Archive: "Unopened", Mappings: "NotTested", GameVersion: null, Error: null });
    Assert.match(page.Log.join(), /did not make the file other/);
});