import type { IDotNetSetup } from "./IDotNetSetup.js";
import type { IHostWindow } from "./IHostWindow.js";
import type { ISettingsStorage } from "./ISettingsStorage.js";

/** What a host supplies to the UI. Holds only standard types. */
export interface IUIHost {
    /** The window, or null where the browser draws the window itself. */
    readonly Window: IHostWindow | null;

    /**
     * The installation of .NET, null where the host brings .NET along, or "Blocked" where it does but the browser does
     * not let .NET run.
     */
    readonly DotNet: IDotNetSetup | "Blocked" | null;

    /** The settings of the user, or null where the web page keeps them in its own storage. */
    readonly Settings: ISettingsStorage | null;

    /** Logs the text of an error that no code of the page handled. */
    ReportError(text: string): void;
}