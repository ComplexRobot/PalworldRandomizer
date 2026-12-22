import type { StoreApi } from "zustand/vanilla";
import type { ISettings } from "./ISettings.ts";

/** The settings of the app, as components follow them, and what the user can change in them. */
export interface ISettingsCommands {
    /** The settings, which only the commands change. */
    readonly State: Pick<StoreApi<ISettings>, "getState" | "getInitialState" | "subscribe">;

    /** Chooses the language of the code. Throws for a language that is not listed, and then changes nothing. */
    ChooseLanguage(code: string): void;
}