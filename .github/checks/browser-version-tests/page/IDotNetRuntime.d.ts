import type { ICallableRuntime } from "../../../../PalworldRandomizer.DomRenderer/Browser/ICallableRuntime.js";

/** The runtime of .NET, with the parts that the tests read and change beside those that the app calls. */
export declare interface IDotNetRuntime extends ICallableRuntime {
    /** The number under which the page finds the runtime. */
    runtimeId?: number;

    /** The settings that the app reads, in which the runtime keeps its number too. */
    getConfig(): ReturnType<ICallableRuntime["getConfig"]> & {
        /** The number under which the page finds the runtime. */
        runtimeId?: number;
    };

    /** Ends .NET with the exit code, for the reason if one is given. */
    readonly exit: (code: number, reason?: Error) => void;

    /** The parts of Emscripten, on which .NET runs. */
    readonly Module: {
        /** Takes memory of .NET, and gives its address or 0 when none is left. */
        readonly _malloc: (size: number) => number;

        /** Ends the program by a fault, for the reason. */
        readonly abort: (reason: string) => void;
    };
}