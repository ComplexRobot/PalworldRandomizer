import { existsSync, readdirSync } from "node:fs";
import Path from "node:path";
import type { UserData } from "../driver/UserData.ts";

/** The folder that the browser of each web view of the user keeps its files in. */
export function BrowserFolders(user: UserData): readonly string[] {
    const folders = Path.join(user.AppFolder, "WebView");
    return existsSync(folders) ? readdirSync(folders).map(name => Path.join(folders, name, "EBWebView")) : [];
}