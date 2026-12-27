import type { IProgramExports } from "./IProgramExports.js";

/** What the .NET runtime of the page offers for calls into the app's main assembly. */
export declare interface ICallableRuntime {
    /** Runs the entry point of the main assembly without arguments and gives its exit code. */
    runMain(): Promise<number>;

    /** The settings of the runtime, with the name of the main assembly. */
    getConfig(): {
        /** The name of the main assembly. */
        readonly mainAssemblyName: string;
    };

    /** What the main assembly, whose name it takes, exports to the page. */
    getAssemblyExports(assemblyName: string): Promise<IProgramExports>;
}