import Assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate as NextTurn } from "node:timers/promises";
import { GameDataRequests } from "../Renderer/GameDataRequests.ts";
import type { GameFilePair } from "../UI/Host/GameFilePair.js";
import { FollowProgram } from "./FollowProgram.ts";
import { GamePath } from "./GamePath.ts";
import type { IAppProgram } from "./IAppProgram.js";
import type { IProgramStates } from "./IProgramStates.js";
import type { ProgramState } from "./ProgramState.js";

/** The files of a request, with letters that JSON text and the system write in their own ways. */
const _files: GameFilePair = {
    Archive: new GamePath("C:\\Spiele für\\Pal \"1\".pak"), Mappings: new GamePath("/游戏/Mappings.usmap"),
};

/** A running program that adds what each line that it gets holds to the list. */
function NotingProgram(lines: unknown[]): IAppProgram {
    return {
        DotNet: { Installed: null, Unneeded: [] },
        HasAnswered: true,
        Ended: new Promise(() => undefined),

        /** Notes what the line holds. */
        Write(line) {
            lines.push(JSON.parse(line));
            return Promise.resolve();
        },
    };
}

/** The number of the request in what a line holds. */
function RequestIn(line: unknown): unknown {
    Assert.ok(typeof line === "object" && line !== null && "Request" in line);
    return line.Request;
}

/** The states of a program, which a test tells with the function beside them. */
function PlannedStates(): readonly [IProgramStates, (state: ProgramState) => void] {
    const watchers: ((state: ProgramState) => void)[] = [];
    const states: IProgramStates = {
        /** Notes the watcher. */
        Watch(changed) {
            watchers.push(changed);
        },
    };
    return [states, state => {
        watchers.forEach(changed => {
            changed(state);
        });
    }];
}

await test("a request waits for the program, hears of its end and goes to the next one", async () => {
    const lines: unknown[] = [];
    const requests = new GameDataRequests<string>(Assert.ifError);
    const [states, tell] = PlannedStates();
    FollowProgram(requests, states);
    const kinds: string[] = [];
    requests.Load(_files, "1.2.3.4", state => {
        kinds.push(state.Kind);
    });
    tell("Waiting");
    Assert.equal(lines.length, 0);
    tell(NotingProgram(lines));
    await NextTurn();
    tell("Stopped");
    tell("Waiting");
    tell(NotingProgram(lines));
    await NextTurn();
    Assert.deepEqual(kinds, ["Waiting", "Stopped", "Waiting"]);
    Assert.equal(lines.length, 2);
    lines.forEach(line => {
        Assert.deepEqual(line, {
            Kind: "Load", Request: RequestIn(line), SavedGameVersion: "1.2.3.4", Archive: _files.Archive.Text,
            Mappings: _files.Mappings.Text,
        });
    });
});

await test("the end of a request reaches the program as a line of its own", async () => {
    const lines: unknown[] = [];
    const requests = new GameDataRequests<string>(Assert.ifError);
    const [states, tell] = PlannedStates();
    FollowProgram(requests, states);
    tell(NotingProgram(lines));
    const end = requests.Load(_files, "", () => undefined);
    await NextTurn();
    end();
    await NextTurn();
    Assert.deepEqual(lines[1], { Kind: "Stop", Request: RequestIn(lines[0]) });
});