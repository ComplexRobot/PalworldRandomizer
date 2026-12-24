import { DataFolder } from "./DataFolder.ts";
import { DotNetFolders } from "./DotNetFolders.ts";
import { LogError } from "./HostLog.ts";

/** The folders in the app's data folder with a .NET that the app installed. */
export function NewDotNetFolders(): DotNetFolders {
    return new DotNetFolders(new DataFolder(), LogError);
}