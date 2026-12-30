import type { IGameDataExports } from "../../../../PalworldRandomizer.DomRenderer/Browser/IGameDataExports.js";
import type { GameFileName } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";
import type { IDotNetRuntime } from "./IDotNetRuntime.js";

/** The parts of the running .NET that the tests use. */
export interface IDotNetCalls extends Pick<IGameDataExports, "Listen" | "Stop"> {
    /** Ends .NET with the exit code. */
    readonly Exit: IDotNetRuntime["exit"];

    /** Has .NET test and load the files, of which it reads the size and the bytes alone. */
    Load(request: number, savedGameVersion: string,
        files: Readonly<Record<GameFileName, Pick<File, "size" | "slice">>>): Promise<void>;

    /** Ends .NET by a fault. */
    Abort(): void;

    /** Takes a block of the memory of .NET with as many bytes. Gives whether one was left. */
    TakeMemory(size: number): boolean;
}