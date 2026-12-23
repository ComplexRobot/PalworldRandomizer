import { DataFolder } from "./DataFolder.ts";
import { DotNetFolders } from "./DotNetFolders.ts";
import { DotNetUpdate } from "./DotNetUpdate.ts";
import { LogError } from "./HostLog.ts";
import type { IAppProcess } from "./IAppProcess.js";
import { NewDotNetServer } from "./NewDotNetServer.ts";

/** Installs a newer patch of .NET for the next start when the app's process runs on a .NET that the app installed. */
export async function UpdateDotNet(app: IAppProcess): Promise<void> {
    if (await app.RunsOnOwnDotNet()) {
        await new DotNetUpdate(new DotNetFolders(new DataFolder()), NewDotNetServer(), LogError).Run();
    }
}