import { readFileSync, statSync } from "node:fs";
import { createServer, type RequestListener, type Server } from "node:http";
import { stripTypeScriptTypes } from "node:module";
import Path from "node:path";
import { ReadPageScript } from "../driver/ReadPageScript.ts";
import { ServerAddress } from "./ServerAddress.ts";

/** The folder of the app on its web server. */
const _root = "PalworldRandomizer/";

/** The page of the app. */
const _pageFile = "index.html";

/** The type of the files of each name extension that a browser needs to know. */
const _types: Readonly<Record<string, string>> = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css",
    ".wasm": "application/wasm", ".json": "application/json", ".png": "image/png", ".ico": "image/x-icon",
    ".ttf": "font/ttf" };

/** Serves the published browser version with the probe and the link to the driver in its page. */
export class AppServer {
    /** The folder of the publication. */
    private readonly _publication: string;

    /** The script element that links a page to the driver. */
    private readonly _scripts: string;

    /** The page of the app with that element. */
    private readonly _page: string;

    /** The open servers. */
    private readonly _servers: Server[] = [];

    /** Serves the publication, whose page connects to the address. */
    public constructor(publication: string, link: string) {
        this._publication = publication;
        const connect = stripTypeScriptTypes(readFileSync(new URL("PageLinkScript.ts", import.meta.url), "utf8"));
        this._scripts = `<script data-link="${link}">${ReadPageScript()}(() => {${connect}\n})();</script>`;
        this._page = readFileSync(Path.join(publication, _pageFile), "utf8")
            .replace("<head>", () => `<head>${this._scripts}`);
    }

    /** Serves the app under a port of its own, where Safari has no data of a page before, and gives the address. */
    public async Serve(): Promise<string> {
        return `${ServerAddress(await this.Listen(this.Answer))}${_root}`;
    }

    /** Serves a page without the app, which Safari shows before the first check, and gives the address. */
    public async ServeEmptyPage(): Promise<string> {
        return ServerAddress(await this.Listen((request, response) => {
            response.writeHead(request.url === "/" ? 200 : 404, { "Content-Type": _types[".html"] });
            response.end(`<!DOCTYPE html><title>Start</title>${this._scripts}`);
        }));
    }

    /** Closes each port. */
    public Close(): void {
        this._servers.forEach(server => {
            server.close();
            server.closeAllConnections();
        });
    }

    /** Opens a port whose requests the function answers. */
    private async Listen(answer: RequestListener): Promise<Server> {
        const server = createServer(answer);
        this._servers.push(server);
        await new Promise<void>(resolve => {
            server.listen(0, "127.0.0.1", resolve);
        });
        return server;
    }

    /** Sends the file of the request, or answers that no such file exists. */
    private readonly Answer: RequestListener = (request, response) => {
        const path = decodeURIComponent(new URL(request.url ?? "", "http://localhost").pathname);
        const name = path.slice(_root.length + 1) || _pageFile;
        const file = Path.join(this._publication, name);

        if (!path.startsWith(`/${_root}`) || !statSync(file, { throwIfNoEntry: false })?.isFile()) {
            response.writeHead(404).end();
            return;
        }

        response.writeHead(200, { "Content-Type": _types[Path.extname(name)] ?? "application/octet-stream",
            "Cache-Control": "no-cache" });
        response.end(name === _pageFile ? this._page : readFileSync(file));
    };
}