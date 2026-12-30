import type { IDotNetCalls } from "./IDotNetCalls.ts";
import type { IDotNetRuntime } from "./IDotNetRuntime.js";
import type { IRuntimeList } from "./IRuntimeList.js";

/**
 * Notes when the entry point of .NET has ended, before which nothing may call .NET. The runtime tells itself to the
 * list that the page holds.
 */
export function NoteDotNet(): void {
    const runtimes: IDotNetRuntime[] = [];
    window.TakenBlocks = 0;

    /** The calls of the runtime. */
    async function Connect(runtime: IDotNetRuntime): Promise<IDotNetCalls> {
        const program = await runtime.getAssemblyExports(runtime.getConfig().mainAssemblyName);
        const { exit, Module: emscripten } = runtime;
        return {
            ...program.PalworldRandomizer.Browser.GameDataCalls,
            Exit: exit,

            /** Takes the block and counts it. */
            TakeMemory(size) {
                const hasBlock = emscripten._malloc(size) !== 0;
                window.TakenBlocks += hasBlock ? 1 : 0;
                return hasBlock;
            },

            /** Has Emscripten end the program. */
            Abort() {
                emscripten.abort("planted");
            },
        };
    }

    /** Finds the runtime of the number. */
    function Find(id: number): IDotNetRuntime | undefined {
        return runtimes[id];
    }

    /** Takes the runtime into the list and gives its number. */
    function Register(runtime: IDotNetRuntime): number {
        const run = runtime.runMain.bind(runtime);
        const id = runtimes.push(runtime) - 1;
        runtime.runtimeId = id;
        runtime.getConfig().runtimeId = id;
        runtime.runMain = async () => {
            const code = await run();
            window.StartedDotNet = Connect(runtime);
            return code;
        };
        return id;
    }

    const parts: Pick<IRuntimeList, "__list"> = { __list: { getRuntime: Find, registerRuntime: Register } };
    window.getDotnetRuntime = Object.assign(Find.bind(null), parts);
}