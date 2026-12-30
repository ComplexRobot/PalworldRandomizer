import { readFile } from "node:fs/promises";
import { createServer, type Server, type ServerResponse } from "node:http";
import Path from "node:path";
import type { Situation } from "./Situation.ts";

/** The type of a file for the browser, by its extension. */
const _types: Readonly<Partial<Record<string, string>>> = {
    ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".ico": "image/x-icon",
    ".json": "application/json", ".wasm": "application/wasm",
};

/** The script of the UI, whose place the script of the questions takes. */
const _ui = "/Assets/UI/StartUI.js";

/** The script of the service worker that .NET needs. */
const _worker = "/IsolationWorker.js";

/** The file of .NET that the page loads first. */
const _dotNet = "/_framework/dotnet.js";

/** The file that a situation changes, with what it then holds, or null where the server has no such file. */
const _changes: Readonly<Partial<Record<Situation, readonly [string, string | null]>>> = {
    NoWorker: [_worker, null],
    UselessWorker: [_worker, ""],
    NoDotNet: [_dotNet, null],
    NoMemory: [_dotNet, "throw new RangeError(\"WebAssembly.Memory(): could not allocate memory\");"],
    BrokenDotNet: [_dotNet, "throw new Error(\"The made-up .NET does not start.\");"],
};

/** Whether the error is that of the system for a file that is not there. */
function IsMissing(error: unknown): boolean {
    return error instanceof Error && "code" in error && error.code === "ENOENT";
}

/** Serves the published browser version, with the questions in the place of its UI and nothing else changed. */
export class PublishedPage {
    /** What the page meets, which decides about the files of .NET and of its service worker. */
    private _situation: Situation = "Usual";

    /** The folder of the published page. */
    private readonly _folder: string;

    /** The script of the questions. */
    private readonly _questions: string;

    /** The server. */
    private readonly _server: Server;

    /** Creates the server, which serves nothing before Start. */
    public constructor(folder: string, questions: string) {
        this._folder = folder;
        this._questions = questions;
        this._server = createServer((request, response) => {
            this.Answer(new URL(request.url ?? "/", "http://page").pathname, response).catch((error: unknown) => {
                response.writeHead(IsMissing(error) ? 404 : 500).end(String(error));
            });
        });
    }

    /** Starts to serve, and settles with the address of the page. */
    public async Start(): Promise<string> {
        await new Promise<void>(resolve => {
            this._server.listen(0, "127.0.0.1", resolve);
        });
        const address = this._server.address();

        if (address === null || typeof address === "string") {
            throw new Error(`The server of the page has no port: ${String(address)}`);
        }

        return `http://127.0.0.1:${String(address.port)}/`;
    }

    /** Serves the page as it is in the situation from now on. */
    public Serve(situation: Situation): void {
        this._situation = situation;
    }

    /** Ends each connection and the server. */
    public Stop(): void {
        this._server.closeAllConnections();
        this._server.close();
    }

    /** Answers with the file of the path, or without one where the situation or the folder lacks it. */
    private async Answer(path: string, response: ServerResponse): Promise<void> {
        const name = path === "/" ? "/index.html" : path;
        const change = _changes[this._situation];

        if (change?.[0] === name && change[1] === null) {
            response.writeHead(404).end();
            return;
        }

        const file = name === _ui ? this._questions : Path.join(this._folder, Path.normalize(name));
        const data = change?.[0] === name ? Buffer.from(change[1] ?? "") : await readFile(file);
        response.writeHead(200, {
            "content-type": _types[Path.extname(name)] ?? "application/octet-stream", "content-length": data.length,
        }).end(data);
    }
}