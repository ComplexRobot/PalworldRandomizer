import { setImmediate as NextTurn } from "node:timers/promises";
import { GameFilesCommands } from "../GameFiles/GameFilesCommands.ts";
import type { GameDataState } from "../Host/GameDataState.js";
import type { IGameData } from "../Host/IGameData.js";
import type { IGameFiles } from "../Host/IGameFiles.js";
import { TestGameData, TestGameFiles } from "../Host/TestHost.ts";
import { Fail, NewSettings } from "../Settings/TestSettings.ts";
import { FollowLoadedGame } from "./FollowLoadedGame.ts";

/** The game files of a test, which hand the settings of the randomizer the lists of the game. */
interface IFollowedGame {
    /** The game files. */
    readonly Files: GameFilesCommands;

    /** Has .NET tell the state of the newest test. */
    readonly Tell: (state: GameDataState) => void;
}

/** What a test plans for the game files. */
interface IPlannedGame {
    /** What the choice of the files does in the place of that which has both files of the last session. */
    readonly Files?: Partial<IGameFiles>;

    /** Whether the host lacks the test of the files. */
    readonly LacksGameData?: true;
}

/** Starts the game files, whose test begins when the app can open both, and has the settings follow the loaded game. */
export async function StartFollowedGame(randomizer: Parameters<typeof FollowLoadedGame>[1],
    plan: IPlannedGame = {}): Promise<IFollowedGame> {
    const data = TestGameData();
    const offered: IGameData | null = plan.LacksGameData === true ? null : data;
    const host = TestGameFiles({ ReadKept: name => Promise.resolve({ Text: name }), ...plan.Files });
    const files = new GameFilesCommands(host, offered, NewSettings("en"), { Log: () => undefined, Show: Fail });
    FollowLoadedGame(files, randomizer);
    files.Start();
    files.ShowPage();
    await NextTurn();
    return { Files: files, Tell: state => data.Requests.at(-1)?.Tell(state) };
}