import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetServer } from "./IDotNetServer.js";

/** Installs a newer patch of .NET beside those that the app installed before, for the next start. */
export class DotNetUpdate {
    /** The folders with a .NET that the app installed. */
    private readonly _folders: IDotNetFolders;

    /** Offers the newest patch. */
    private readonly _server: IDotNetServer;

    /** Takes each error for a developer. */
    private readonly _logError: (error: unknown) => void;

    /** Takes the folders, the server and what logs an error. */
    public constructor(folders: IDotNetFolders, server: IDotNetServer, logError: (error: unknown) => void) {
        this._folders = folders;
        this._server = server;
        this._logError = logError;
    }

    /**
     * Installs the newest patch if the app has none as new, unless it looked for one within the last day. Never fails:
     * without a network it does nothing, and it logs why anything else went wrong.
     */
    public async Run(): Promise<void> {
        try {
            await this.Look();
        } catch (error: unknown) {
            const isUnreached = error instanceof DotNetSetupError && error.Reason === "NoConnection";

            if (!isUnreached || navigator.onLine) {
                this._logError(error);
            }
        }
    }

    /** Looks for a newer patch and installs it. A look counts once the server told its newest patch. */
    private async Look(): Promise<void> {
        if (await this._folders.LookedToday()) {
            return;
        }

        const newest = await this._server.Newest();
        await this._folders.NoteLook();

        if (await this._folders.Lacks(newest.Version)) {
            await this._folders.Add(await this._server.Load(newest, () => undefined));
        }
    }
}