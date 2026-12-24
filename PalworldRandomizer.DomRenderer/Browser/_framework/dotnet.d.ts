/** The settings of the .NET runtime that the scripts set. */
declare interface IMonoConfig {
    /** The number of Web Workers that the runtime starts for its threads before the app runs. */
    pthreadPoolInitialSize?: number;
}

/** The .NET runtime once it is created. */
declare interface IRuntimeApi {
    /** Runs the entry point of the app's main assembly without arguments and gives its exit code. */
    runMain(): Promise<number>;

    /** Gives the [JSImport] methods that name the module the functions of the object, each under its own name. */
    setModuleImports(moduleName: string, moduleImports: object): void;
}

/** Configures and creates the .NET runtime. */
declare interface IDotnetHostBuilder {
    /** Turns the runtime's diagnostic tracing on or off. */
    withDiagnosticTracing(enabled: boolean): IDotnetHostBuilder;

    /** Merges the settings into those of the runtime. */
    withConfig(config: IMonoConfig): IDotnetHostBuilder;

    /** Creates the runtime. */
    create(): Promise<IRuntimeApi>;
}

/** The builder of the .NET runtime, which the module _framework/dotnet.js of the published app exports. */
declare const dotnet: IDotnetHostBuilder;

export { dotnet };