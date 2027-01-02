import { readFile } from "node:fs/promises";
import type { ServerResponse } from "node:http";
import Path from "node:path";
import { ContentTypeOf } from "../web-server/ContentTypeOf.ts";
import { LocalServer } from "../web-server/LocalServer.ts";
import type { Situation } from "./Situation.ts";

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
    private readonly _server: LocalServer;

    /** Creates the server, which serves nothing before Start. */
    public constructor(folder: string, questions: string) {
        this._folder = folder;
        this._questions = questions;
        this._server = new LocalServer((request, response) => {
            this.Answer(new URL(request.url ?? "/", "http://page").pathname, response).catch((error: unknown) => {
                response.writeHead(IsMissing(error) ? 404 : 500).end(String(error));
            });
        });
    }

    /** Starts to serve, and settles with the address of the page. */
    public Start(): Promise<string> {
        return this._server.Open();
    }

    /** Serves the page as it is in the situation from now on. */
    public Serve(situation: Situation): void {
        this._situation = situation;
    }

    /** Ends each connection and the server. */
    public Stop(): void {
        this._server.Close();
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
            "content-type": ContentTypeOf(name), "content-length": data.length,
        }).end(data);
    }
}