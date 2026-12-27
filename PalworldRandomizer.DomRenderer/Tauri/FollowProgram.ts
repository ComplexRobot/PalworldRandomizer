import type { GameDataRequests } from "../Renderer/GameDataRequests.ts";
import type { IProgramStates } from "./IProgramStates.js";
import { ProgramCalls } from "./ProgramCalls.ts";

/**
 * Hands the requests for the game data to the app's program whenever it runs. Before that they wait, also after a
 * failed installation of .NET, until another try brings it. They hear that .NET has stopped when the program did not
 * start and once it ended.
 */
export function FollowProgram(requests: GameDataRequests<string>, program: IProgramStates): void {
    program.Watch(state => {
        requests.NoteDotNet(typeof state === "string" ? state : new ProgramCalls(state));
    });
}