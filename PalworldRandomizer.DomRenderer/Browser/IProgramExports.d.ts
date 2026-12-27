import type { IGameDataExports } from "./IGameDataExports.js";

/** What the app's main assembly exports to the page, by its namespaces and classes. */
export interface IProgramExports {
    /** The namespace of the app. */
    readonly PalworldRandomizer: {
        /** The namespace of the browser version. */
        readonly Browser: {
            /** The class with the calls for the game files. */
            readonly GameDataCalls: IGameDataExports;
        };
    };
}