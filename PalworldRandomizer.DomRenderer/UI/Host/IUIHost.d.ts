import type { IHostWindow } from "./IHostWindow.js";

/** What a host supplies to the UI. Holds only standard types. */
export interface IUIHost {
    /** The kind of build that shows the UI. */
    readonly BuildKind: "Desktop" | "Browser";

    /** The window, or null where the browser draws the window itself. */
    readonly Window: IHostWindow | null;

    /** Logs the text of an error that no code of the page handled. */
    ReportError(text: string): void;
}