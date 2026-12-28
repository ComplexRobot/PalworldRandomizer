import type { ICallableRuntime } from "../ICallableRuntime.js";
import type { IImportingRuntime } from "../IImportingRuntime.js";

/** The settings of the .NET runtime that the scripts set. */
declare interface IMonoConfig {
    /** The number of Web Workers that the runtime starts for its threads before the app runs. */
    pthreadPoolInitialSize?: number;
}

/** The assemblies of the app, which the publication lists for the runtime. */
declare interface IRuntimeResources {
    /** The assemblies that are in the memory of the runtime before it starts. */
    readonly coreAssembly: unknown[];

    /** The assemblies that the runtime also loads while it starts. */
    readonly assembly: unknown[];
}

/** The part of Emscripten that manages the workers of the runtime's threads. */
declare interface IThreadPool {
    /** Loads the runtime in the worker, and gives the worker once it is ready. The runtime calls it for each worker. */
    loadWasmModuleToWorker: (worker: Worker) => Promise<Worker>;
}

/** The Emscripten module of the .NET runtime. */
declare interface IEmscriptenModule {
    /** The part that manages the workers. */
    readonly PThread: IThreadPool;
}

/** The settings of the Emscripten module that the scripts set. The runtime can tell its end more than once. */
declare interface IModuleConfig {
    /** Changes the settings of the publication before the runtime loads its files. */
    onConfigLoaded?: (config: { readonly resources: IRuntimeResources }) => void;

    /** Runs before the runtime starts and before it loads a worker. */
    preRun?: (module: IEmscriptenModule) => void;

    /** Takes the reason of an end by a fault, which can be missing. */
    onAbort(reason: unknown): void;

    /** Takes the exit code of each end. */
    onExit(code: number): void;
}

/** Configures and creates the .NET runtime. */
declare interface IDotnetHostBuilder {
    /** Turns the runtime's diagnostic tracing on or off. */
    withDiagnosticTracing(enabled: boolean): IDotnetHostBuilder;

    /** Merges the settings into those of the runtime. */
    withConfig(config: IMonoConfig): IDotnetHostBuilder;

    /** Merges the settings into those of the runtime's Emscripten module. */
    withModuleConfig(config: IModuleConfig): IDotnetHostBuilder;

    /** Creates the runtime. */
    create(): Promise<ICallableRuntime & IImportingRuntime>;
}

/** The builder of the .NET runtime, which the module _framework/dotnet.js of the published app exports. */
declare const dotnet: IDotnetHostBuilder;

export { dotnet };