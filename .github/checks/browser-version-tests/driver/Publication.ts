import type { IncomingMessage, ServerResponse } from "node:http";
import Path from "node:path";
import { ContentTypeOf } from "../../web-server/ContentTypeOf.ts";
import { LocalServer } from "../../web-server/LocalServer.ts";
import type { IServerFaults } from "./IServerFaults.ts";
import type { PublishedFiles } from "./PublishedFiles.ts";

/** The path under which the server has the app, as GitHub Pages does. */
const _folder = "PalworldRandomizer/";
const _subpath = `/${_folder}`;

/** The name of the script of the service worker, and a script that becomes active and answers no request. */
const _workerName = "IsolationWorker.js";
const _idleWorker = "addEventListener('install', () => skipWaiting());";

/** The name of the page of the app, which the server also gives for the subpath alone. */
const _page = "index.html";

/** A web server with the published app under a subpath, which sends no isolation headers and can have faults. */
export class Publication {
    /** The files of the app. */
    private readonly _files: PublishedFiles;

    /** What the server does wrong. */
    private readonly _faults: IServerFaults;

    /** The server. */
    private readonly _server: LocalServer;

    /** The address of the app. */
    private _address = "";

    /** The assemblies for which the page did not ask yet. */
    private readonly _missing: Set<string>;

    /** Settles once the page asked for every assembly. */
    private readonly _allAsked = Promise.withResolvers<undefined>();

    /** Settles at the first request for a held file. */
    private readonly _asked = Promise.withResolvers<undefined>();

    /** Settles when the held files may go. */
    private readonly _released = Promise.withResolvers<undefined>();

    /** The path of each request. */
    private readonly _paths: string[] = [];

    /** Creates the server, which does not listen yet. */
    private constructor(files: PublishedFiles, faults: IServerFaults) {
        this._files = files;
        this._faults = faults;
        this._missing = new Set(files.Assemblies);
        this._server = new LocalServer((request, response) => {
            this.Answer(request, response).catch((error: unknown) => {
                response.destroy(error instanceof Error ? error : new Error(String(error)));
            });
        });
    }

    /** Starts a server with the faults. */
    public static async Start(files: PublishedFiles, faults: IServerFaults): Promise<Publication> {
        const publication = new Publication(files, faults);
        publication._address = `${await publication._server.Open()}${_folder}`;
        return publication;
    }

    /** The address of the app. */
    public get Address(): string {
        return this._address;
    }

    /** The paths that the page asked for so far, in their order. */
    public get Paths(): readonly string[] {
        return this._paths;
    }

    /** The paths among them that lie outside the subpath. */
    public get OutsidePaths(): readonly string[] {
        return this._paths.filter(path => !path.startsWith(_subpath));
    }

    /** Settles once the page asked for a file that the server holds back. */
    public async Asked(): Promise<void> {
        await this._asked.promise;
    }

    /** Sends the files that the server held back, and holds back none from now on. */
    public Release(): void {
        this._released.resolve(undefined);
    }

    /** Ends the server with every connection. */
    public Stop(): void {
        this.Release();
        this._server.Close();
    }

    /** Answers the request with the file or with the fault for it. */
    private async Answer(request: IncomingMessage, response: ServerResponse): Promise<void> {
        const { pathname: path } = new URL(request.url ?? "/", "http://localhost");
        this._paths.push(path);
        const name = Path.posix.basename(path);
        const content = path.startsWith(_subpath) ? this.ContentOf(path.slice(_subpath.length)) : null;

        if (this.Holds(name)) {
            this._asked.resolve(undefined);
            await this._released.promise;
        }

        if (content === null || this._faults.Refused?.test(name) === true) {
            response.writeHead(404).end();
            return;
        }

        response.writeHead(200, {
            "content-type": ContentTypeOf(path === _subpath ? _page : path), "content-length": content.length,
        });

        if (this._faults.Broken?.test(name) === true) {
            // The page asks for the assemblies while it reads this file. A break before that can drop the first half.
            response.write(content.subarray(0, content.length / 2));
            await this._allAsked.promise;
            request.socket.resetAndDestroy();
        } else {
            response.end(content);
        }
    }

    /** What the server sends for the path below the subpath, or null for a missing file. */
    private ContentOf(path: string): Buffer | null {
        return this._faults.IdleWorker === true && path === _workerName ? Buffer.from(_idleWorker)
            : this._files.Read(path === "" ? _page : path);
    }

    /** Whether the server holds back the file of the name, for which the page asks now. */
    private Holds(name: string): boolean {
        const isLast = this._missing.delete(name) && this._missing.size === 0;

        if (isLast) {
            this._allAsked.resolve(undefined);
        }

        return this._faults.Held?.test(name) === true || (this._faults.HoldsLastAssembly === true && isLast);
    }
}