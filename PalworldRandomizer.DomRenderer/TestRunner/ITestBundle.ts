/** The test files of the app in one bundle. */
export interface ITestBundle {
    /** The path of the bundle. */
    readonly Path: string;

    /** The paths of the test files from the folder of the renderer. */
    readonly Files: readonly string[];
}