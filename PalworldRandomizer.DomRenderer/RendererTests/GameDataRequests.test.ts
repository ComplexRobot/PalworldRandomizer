import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { GameDataRequests } from "../Renderer/GameDataRequests.ts";
import type { IGameDataCalls } from "../Renderer/IGameDataCalls.js";
import type { GameDataState } from "../UI/Host/GameDataState.js";
import type { GameFilePair } from "../UI/Host/GameFilePair.js";
import type { IGameFile } from "../UI/Host/IGameFile.js";
import { CollectErrors } from "./CollectErrors.ts";
import { ReadLists, SentLists } from "./TestLists.ts";

/** The game version of the last loading in the tests. */
const _lastVersion = "1.2.3.4";

/** The files of a request. */
const _files: GameFilePair = { Archive: { Text: "a.pak" }, Mappings: { Text: "m.usmap" } };

/** A .NET that notes each call, as "Load 3 a.pak m.usmap 1.2.3.4" and "Stop 3", and opens a file as its text. */
class PlannedDotNet implements IGameDataCalls<string> {
    /** The calls. */
    private readonly _calls: string[] = [];

    /** Opens a file. */
    private readonly _open: (file: IGameFile) => Promise<string>;

    /** Takes what opens a file in place of its text. */
    public constructor(open = (file: IGameFile) => Promise.resolve(file.Text)) {
        this._open = open;
    }

    /** The calls in their order. */
    public get Calls(): readonly string[] {
        return this._calls;
    }

    /** The number of the last request. */
    public get Request(): number {
        return Number(this._calls.findLast(call => call.startsWith("Load"))?.split(" ")[1]);
    }

    /** Opens the file. */
    public Open(file: IGameFile): Promise<string> {
        return this._open(file);
    }

    /** Notes the request. */
    public Load(...[request, savedGameVersion, files]: Parameters<IGameDataCalls<string>["Load"]>): Promise<void> {
        this._calls.push(`Load ${String(request)} ${files.Archive} ${files.Mappings} ${savedGameVersion}`);
        return Promise.resolve();
    }

    /** Notes the end of the request. */
    public Stop(request: number): Promise<void> {
        this._calls.push(`Stop ${String(request)}`);
        return Promise.resolve();
    }
}

/** Asks for the files, and returns the list of the states that the request gets and what ends it. */
function Ask(requests: GameDataRequests<string>): readonly [readonly GameDataState[], () => void] {
    const states: GameDataState[] = [];
    const end = requests.Load(_files, _lastVersion, state => {
        states.push(state);
    });
    return [states, end];
}

/** The message in which .NET tells a state of the request. */
function Message(request: number, state: GameDataState): string {
    const lists = state.Kind === "Ready" ? { Lists: SentLists() } : {};
    return JSON.stringify({ ...state, ...lists, Request: request });
}

await test("a request waits for .NET, goes to it once it runs and gets each state", async () => {
    const requests = new GameDataRequests<string>(Assert.ifError);
    const dotNet = new PlannedDotNet();
    const [states] = Ask(requests);
    requests.NoteDotNet("Waiting");
    Assert.deepEqual(states, [{ Kind: "Waiting" }]);
    requests.NoteDotNet(dotNet);
    await NextTurn();
    Assert.deepEqual(dotNet.Calls, [`Load ${String(dotNet.Request)} a.pak m.usmap ${_lastVersion}`]);
    const told: readonly GameDataState[] = [
        { Kind: "Testing" },
        { Kind: "Refused", Archive: "Passed", Mappings: "OutOfDate", GameVersion: "1.2.4.5", Error: "old" },
        { Kind: "Refused", Archive: "Unreadable", Mappings: "NotTested", GameVersion: null, Error: "short" },
        { Kind: "Loading", GameVersion: "1.2.4.5" },
        { Kind: "Ready", GameVersion: "1.2.4.5", Lists: ReadLists() },
        { Kind: "LoadingFailed", GameVersion: "1.2.4.5", Error: "planted" },
    ];
    told.forEach(state => {
        requests.Take(Message(dotNet.Request, state));
    });
    Assert.deepEqual(states, [{ Kind: "Waiting" }, ...told]);
});

await test("a new request and the end of one stop the work of .NET, and no older state counts", async () => {
    const requests = new GameDataRequests<string>(Assert.ifError);
    const dotNet = new PlannedDotNet();
    requests.NoteDotNet(dotNet);
    const [first, endFirst] = Ask(requests);
    await NextTurn();
    const firstNumber = dotNet.Request;
    const [second, endSecond] = Ask(requests);
    await NextTurn();
    const secondNumber = dotNet.Request;
    endFirst();
    requests.Take(Message(firstNumber, { Kind: "Testing" }));
    requests.Take(Message(secondNumber, { Kind: "Testing" }));
    endSecond();
    endSecond();
    requests.Take(Message(secondNumber, { Kind: "Ready", GameVersion: _lastVersion, Lists: ReadLists() }));
    requests.NoteDotNet("Stopped");
    Assert.deepEqual([first, second], [[], [{ Kind: "Testing" }]]);
    Assert.deepEqual(dotNet.Calls.map(call => call.split(" ").slice(0, 2).join(" ")), [
        `Load ${String(firstNumber)}`, `Stop ${String(firstNumber)}`,
        `Load ${String(secondNumber)}`, `Stop ${String(secondNumber)}`,
    ]);
});

await test("the newest request goes on when .NET runs again, also after its last state", async () => {
    const requests = new GameDataRequests<string>(Assert.ifError);
    const [before, after] = [new PlannedDotNet(), new PlannedDotNet()];
    requests.NoteDotNet("Stopped");
    const [states] = Ask(requests);
    requests.NoteDotNet(before);
    await NextTurn();
    const ready: GameDataState = { Kind: "Ready", GameVersion: _lastVersion, Lists: ReadLists() };
    requests.Take(Message(before.Request, ready));
    requests.NoteDotNet("Stopped");
    requests.Take(Message(before.Request, { Kind: "Testing" }));
    requests.NoteDotNet("Waiting");
    requests.NoteDotNet(after);
    await NextTurn();
    requests.Take(Message(before.Request, { Kind: "Testing" }));
    requests.Take(Message(after.Request, ready));
    Assert.deepEqual(states, [{ Kind: "Stopped" }, ready, { Kind: "Stopped" }, { Kind: "Waiting" }, ready]);
    Assert.deepEqual([before.Calls.length, after.Calls.length], [1, 1]);
});

await test("a request that ends while its files open never reaches .NET", async () => {
    const requests = new GameDataRequests<string>(Assert.ifError);
    const opened = Promise.withResolvers<string>();
    const dotNet = new PlannedDotNet(() => opened.promise);
    requests.NoteDotNet(dotNet);
    Ask(requests);
    const [states, end] = Ask(requests);
    end();
    opened.resolve("late");
    await NextTurn();
    Assert.equal(dotNet.Calls.some(call => call.startsWith("Load")), false);
    Assert.deepEqual(states, []);
});

await test("a file that the page cannot open for .NET is told and logged", async () => {
    const errors = CollectErrors();
    const requests = new GameDataRequests<string>(errors.Log);
    const dotNet = new PlannedDotNet(file => file === _files.Archive ? Promise.reject(new Error("planted"))
        : Promise.resolve(file.Text));
    requests.NoteDotNet(dotNet);
    const [states] = Ask(requests);
    await NextTurn();
    Assert.deepEqual(states,
        [{ Kind: "Refused", Archive: "Unopened", Mappings: "NotTested", GameVersion: null, Error: null }]);
    Assert.deepEqual(errors.Texts, ["Error: planted"]);
    Assert.deepEqual(dotNet.Calls, []);
});

await test("a request that does not reach .NET is told as stopped, and the next one tries again", async () => {
    const errors = CollectErrors();
    const requests = new GameDataRequests<string>(errors.Log);
    const dotNet = new PlannedDotNet();
    const load = dotNet.Load.bind(dotNet);
    dotNet.Load = () => Promise.reject(new Error("planted"));
    requests.NoteDotNet(dotNet);
    const [states] = Ask(requests);
    await NextTurn();
    Assert.deepEqual(states, [{ Kind: "Stopped" }]);
    Assert.deepEqual(errors.Texts, ["Error: planted"]);
    dotNet.Load = load;
    Ask(requests);
    await NextTurn();
    Assert.equal(dotNet.Calls.at(-1)?.startsWith("Load"), true);
});

await test("a message that is no state is logged with its text and changes nothing", async () => {
    const errors = CollectErrors();
    const requests = new GameDataRequests<string>(errors.Log);
    const dotNet = new PlannedDotNet();
    requests.NoteDotNet(dotNet);
    const [states] = Ask(requests);
    await NextTurn();
    const request = `"Request":${String(dotNet.Request)}`;
    const messages: readonly string[] = [
        "{",
        "[]",
        "null",
        "{\"Kind\":\"Testing\"}",
        `{"Kind":"Waiting",${request}}`,
        `{"Kind":"Ready",${request}}`,
        `{"Kind":"Ready","GameVersion":"1",${request}}`,
        `{"Kind":"Ready","GameVersion":"1","Lists":{"Areas":[]},${request}}`,
        `{"Kind":"Loading","GameVersion":null,${request}}`,
        `{"Kind":"LoadingFailed","GameVersion":"1",${request}}`,
        `{"Kind":"Refused","Archive":"toString","Mappings":"Passed","GameVersion":null,"Error":"",${request}}`,
        `{"Kind":"Refused","Archive":"Passed","Mappings":"Passed","Error":"",${request}}`,
        `{"Kind":"Refused","Archive":"Passed","Mappings":"Passed","GameVersion":null,"Error":null,${request}}`,
    ];
    messages.forEach(message => {
        requests.Take(message);
    });
    Assert.deepEqual(states, []);
    Assert.equal(errors.Texts.length, messages.length);
    messages.forEach((message, index) => {
        Assert.ok(errors.Texts[index]?.includes(message));
    });
});