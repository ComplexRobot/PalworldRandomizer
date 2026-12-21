/** A view of .NET memory that .NET hands to a script, valid until it is disposed. */
export declare interface IMemoryView {
    /** Copies the viewed bytes into a new array. */
    slice(): Uint8Array<ArrayBuffer>;

    /** Releases the view. */
    dispose(): void;
}

/** The settings of the .NET runtime that the scripts read or set. */
export declare interface IMonoConfig {
    /** The name of the assembly whose entry point starts the app. */
    mainAssemblyName?: string;

    /** The number of Web Workers that the runtime starts for its threads before the app runs. */
    pthreadPoolInitialSize?: number;

    /**
     * Whether a script on the page's thread may call C# and wait for the answer, and what a blocking wait of C# inside
     * such a call does.
     */
    jsThreadBlockingMode?: "PreventSynchronousJSExport" | "ThrowWhenBlockingWait" | "WarnWhenBlockingWait"
        | "DangerousAllowBlockingWait";
}

/** The .NET runtime once it is created. */
export declare interface IRuntimeApi {
    /** The settings that the runtime runs with. */
    getConfig(): IMonoConfig;

    /** Runs the entry point of the assembly with the arguments and gives its exit code. */
    runMain(mainAssemblyName?: string, args?: string[]): Promise<number>;

    /** Gives the [JSImport] methods that name the module the functions of the object, each under its own name. */
    setModuleImports(moduleName: string, moduleImports: object): void;
}

/** Configures and creates the .NET runtime. */
export declare interface IDotnetHostBuilder {
    /** Turns the runtime's diagnostic tracing on or off. */
    withDiagnosticTracing(enabled: boolean): IDotnetHostBuilder;

    /** Hands the arguments in the query of the page address to the app. */
    withApplicationArgumentsFromQuery(): IDotnetHostBuilder;

    /** Merges the settings into those of the runtime. */
    withConfig(config: IMonoConfig): IDotnetHostBuilder;

    /** Creates the runtime. */
    create(): Promise<IRuntimeApi>;
}

/** The builder of the .NET runtime, which the module _framework/dotnet.js of the published app exports. */
export declare const dotnet: IDotnetHostBuilder;