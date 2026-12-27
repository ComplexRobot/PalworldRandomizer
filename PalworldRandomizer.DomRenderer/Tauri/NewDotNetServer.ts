import { fetch } from "@tauri-apps/plugin-http";
import { DotNetServer } from "./DotNetServer.ts";
import { DotNetSystem } from "./DotNetSystem.ts";
import { UnpackInWorker } from "./UnpackInWorker.ts";

/** Asks a server for the file at the address. Follows no redirect, which could lead away from Microsoft's server. */
function FetchDirectly(address: string, options: RequestInit): Promise<Response> {
    return fetch(address, { ...options, maxRedirections: 0 });
}

/** Microsoft's server, which offers .NET for the system of the app. */
export function NewDotNetServer(): DotNetServer {
    return new DotNetServer(FetchDirectly, UnpackInWorker, DotNetSystem().RuntimeId);
}