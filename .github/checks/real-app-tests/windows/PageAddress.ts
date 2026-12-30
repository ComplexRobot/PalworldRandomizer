import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import Path from "node:path";
import { HasCode, HeldCodes } from "../driver/HasCode.ts";
import type { UserData } from "../driver/UserData.ts";
import { PartOf, TextOf } from "./BrowserMessage.ts";

/** The first line of the file, empty while the browser that writes it still holds it. */
function FirstLine(file: string): string {
    try {
        return readFileSync(file, "utf8").split("\n")[0] ?? "";
    } catch (error: unknown) {
        if (HasCode(error, ...HeldCodes)) {
            return "";
        }

        throw error;
    }
}

/** The list of the pages at the port, empty while nothing answers there. */
async function PagesAt(port: string): Promise<unknown> {
    try {
        return await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    } catch (error: unknown) {
        // The function fetch throws this type when the connection fails.
        if (error instanceof TypeError) {
            return [];
        }

        throw error;
    }
}

/**
 * The address at which the browser of the web view answers for its page, or null before it does. The browser writes its
 * port into a file, and an earlier start can have left such a file behind.
 */
export async function PageAddress(user: UserData, startTime: number): Promise<string | null> {
    const folders = Path.join(user.AppFolder, "WebView");
    const files = existsSync(folders) ? readdirSync(folders).map(name =>
        Path.join(folders, name, "EBWebView", "DevToolsActivePort")) : [];
    const port = files.filter(file => existsSync(file) && statSync(file).mtimeMs >= startTime).map(FirstLine)
        .find(line => line !== "");

    if (port === undefined) {
        return null;
    }

    const pages = await PagesAt(port);
    const page: unknown = Array.isArray(pages) ? pages.find(entry => PartOf(entry, "type") === "page"
        && TextOf(entry, "url").startsWith("http")) : undefined;
    return TextOf(page, "webSocketDebuggerUrl") || null;
}