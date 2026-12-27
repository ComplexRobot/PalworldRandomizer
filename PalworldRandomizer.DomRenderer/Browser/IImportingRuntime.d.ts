/** What the .NET runtime of the page offers for the functions of the page. */
export declare interface IImportingRuntime {
    /** Lets .NET import the functions under the name of the module. */
    setModuleImports(moduleName: string, moduleImports: object): void;
}