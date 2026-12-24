import { openUrl } from "@tauri-apps/plugin-opener";
import { DotNetSetup } from "./DotNetSetup.ts";
import { LogError } from "./HostLog.ts";
import { NewDotNetFolders } from "./NewDotNetFolders.ts";
import { NewDotNetServer } from "./NewDotNetServer.ts";

/** The installation of .NET for the app, from Microsoft into the app's data folder. */
export function NewDotNetSetup(): DotNetSetup {
    return new DotNetSetup(NewDotNetFolders(), NewDotNetServer(), openUrl, LogError);
}