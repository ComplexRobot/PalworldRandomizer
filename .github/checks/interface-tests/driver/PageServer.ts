import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import type { ServerResponse } from "node:http";
import { join, normalize } from "node:path";
import { HostFolder } from "../../host-questions/Paths.ts";
import { IsObject } from "../../made-up-host/IsObject.ts";
import { ContentTypeOf } from "../../web-server/ContentTypeOf.ts";
import { LocalServer } from "../../web-server/LocalServer.ts";

/** The file of the page. */
const _page = "index.html";

/** The member of the value, which has to be an object. */
function Member(value: unknown, name: string): unknown {
    if (!IsObject(value)) {
        throw new TypeError(`tauri.conf.json has no object with ${name}.`);
    }

    return value[name];
}

/**
 * The content policy of the desktop app, which forbids whatever it does not name. Tauri adds the hash of the style in
 * the page to it, as this does.
 */
function PolicyFor(page: string): string {
    const settings: unknown = JSON.parse(readFileSync(join(HostFolder, "tauri.conf.json"), "utf8"));
    const policy = Member(Member(Member(settings, "app"), "security"), "csp");
    const [, style] = /<style>([^<]*)<\/style>/.exec(page.replaceAll("\r\n", "\n")) ?? [];

    if (!IsObject(policy) || style === undefined) {
        throw new Error(`${style === undefined ? "The page has no style" : "tauri.conf.json has no policy"} to check.`);
    }

    const hash = createHash("sha256").update(style).digest("base64");
    return Object.entries(policy).map(([name, sources]) =>
        `${name} ${String(sources)}${name === "style-src" ? ` 'sha256-${hash}'` : ""}`).join("; ");
}

/** Serves the built page on this machine, under the content policy of the desktop app. */
export class PageServer {
    /** The folder of the page. */
    private readonly _folder: string;

    /** The files that were asked for, by their paths. */
    private readonly _files = new Map<string, Promise<Buffer>>();

    /** The content policy of the page. */
    private readonly _policy: string;

    /** The server. */
    private readonly _server: LocalServer;

    /** Creates the server of the folder, which serves nothing before Start. */
    constructor(folder: string) {
        this._folder = folder;
        this._policy = PolicyFor(readFileSync(join(folder, _page), "utf8"));
        this._server = new LocalServer((request, response) => {
            this.Answer(new URL(request.url ?? "/", "http://page").pathname, response).catch((error: unknown) => {
                response.writeHead(404).end(String(error));
            });
        });
    }

    /** Starts to serve, and settles with the address of the page. */
    async Start(): Promise<string> {
        return `${await this._server.Open()}${_page}`;
    }

    /** Ends each connection and the server. */
    Stop(): void {
        this._server.Close();
    }

    /** Answers with the file of the path. */
    private async Answer(path: string, response: ServerResponse): Promise<void> {
        const file = this._files.get(path) ?? readFile(join(this._folder, normalize(path)));
        this._files.set(path, file);
        const data = await file;
        response.writeHead(200, {
            "content-type": ContentTypeOf(path), "content-length": data.length, "cache-control": "max-age=600",
            "content-security-policy": this._policy,
        }).end(data);
    }
}