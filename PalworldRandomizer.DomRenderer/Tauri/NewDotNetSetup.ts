import { openUrl } from "@tauri-apps/plugin-opener";
import { DataFolder } from "./DataFolder.ts";
import { DotNetFolders } from "./DotNetFolders.ts";
import { DotNetSetup } from "./DotNetSetup.ts";
import { LogError } from "./HostLog.ts";
import { NewDotNetServer } from "./NewDotNetServer.ts";

/** The installation of .NET for the app, from Microsoft into the app's data folder. */
export function NewDotNetSetup(): DotNetSetup {
    return new DotNetSetup(new DotNetFolders(new DataFolder()), NewDotNetServer(), openUrl, LogError);
}