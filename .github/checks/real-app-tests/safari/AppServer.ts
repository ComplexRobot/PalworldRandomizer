import { readFileSync, statSync } from "node:fs";
import type { RequestListener } from "node:http";
import { stripTypeScriptTypes } from "node:module";
import Path from "node:path";
import { ContentTypeOf } from "../../web-server/ContentTypeOf.ts";
import { LocalServer } from "../../web-server/LocalServer.ts";
import { ReadPageScript } from "../driver/ReadPageScript.ts";

/** The folder of the app on its web server. */
const _root = "PalworldRandomizer/";

/** The page of the app. */
const _pageFile = "index.html";

/** Serves the published browser version with the probe and the link to the driver in its page. */
export class AppServer {
    /** The folder of the publication. */
    private readonly _publication: string;

    /** The script element that puts the probe into a page and links the page to the driver. */
    private readonly _scripts: string;

    /** The page of the app with that element. */
    private readonly _page: string;

    /** The open servers. */
    private readonly _servers: LocalServer[] = [];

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
        return `${await this.Listen(this.Answer)}${_root}`;
    }

    /** Serves a page without the app, which Safari shows before and after each check, and gives the address. */
    public ServeEmptyPage(): Promise<string> {
        return this.Listen((request, response) => {
            response.writeHead(request.url === "/" ? 200 : 404, { "Content-Type": ContentTypeOf(_pageFile) });
            response.end(`<!DOCTYPE html><title>Start</title>${this._scripts}`);
        });
    }

    /** Closes each port. */
    public Close(): void {
        this._servers.forEach(server => {
            server.Close();
        });
    }

    /** Opens a port whose requests the function answers, and gives its address. */
    private Listen(answer: RequestListener): Promise<string> {
        const server = new LocalServer(answer);
        this._servers.push(server);
        return server.Open();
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

        response.writeHead(200, { "Content-Type": ContentTypeOf(name),
            "Cache-Control": "no-cache" });
        response.end(name === _pageFile ? this._page : readFileSync(file));
    };
}