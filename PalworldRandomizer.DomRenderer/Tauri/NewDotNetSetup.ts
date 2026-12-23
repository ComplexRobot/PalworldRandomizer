import { fetch } from "@tauri-apps/plugin-http";
import { openUrl } from "@tauri-apps/plugin-opener";
import { DataFolder } from "./DataFolder.ts";
import { DotNetFolders } from "./DotNetFolders.ts";
import { DotNetSetup } from "./DotNetSetup.ts";
import { DotNetSystem } from "./DotNetSystem.ts";
import { DownloadDotNet } from "./DownloadDotNet.ts";
import { LogError } from "./HostLog.ts";

/** Asks a server for the file at the address. Follows no redirect, which could lead away from Microsoft's server. */
function FetchDirectly(address: string, options: RequestInit): Promise<Response> {
    return fetch(address, { ...options, maxRedirections: 0 });
}

/** The installation of .NET for the app, from Microsoft into the app's data folder. */
export function NewDotNetSetup(): DotNetSetup {
    const folders = new DotNetFolders(new DataFolder());
    const runtimeId = DotNetSystem().RuntimeId;
    return new DotNetSetup(folders, progressed => DownloadDotNet(FetchDirectly, runtimeId, progressed), openUrl,
        LogError);
}