import { ErrorText } from "../Renderer/ErrorText.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetServer } from "./IDotNetServer.js";

/** Installs a newer patch of .NET beside those that the app installed before, for the next start. */
export class DotNetUpdate {
    /** The folders with a .NET that the app installed. */
    private readonly _folders: IDotNetFolders;

    /** Offers the newest patch. */
    private readonly _server: IDotNetServer;

    /** Takes the text of each error for a developer. */
    private readonly _log: (text: string) => void;

    /** Installs what the server offers into a new one of the folders. */
    public constructor(folders: IDotNetFolders, server: IDotNetServer, log: (text: string) => void) {
        this._folders = folders;
        this._server = server;
        this._log = log;
    }

    /**
     * Installs the newest patch if the app has none as new, unless it looked for one within the last day. Never fails:
     * without internet it does nothing, and it logs why anything else went wrong.
     */
    public async Run(): Promise<void> {
        try {
            await this.Look();
        } catch (error: unknown) {
            if (!(error instanceof DotNetSetupError && error.Reason === "NoConnection")) {
                this._log(ErrorText(error));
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