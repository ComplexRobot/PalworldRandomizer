import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { text } from "node:stream/consumers";
import type { IJsonReader } from "../driver/IJsonReader.ts";
import type { IPageFault } from "./IPageFault.ts";
import type { IPageMessage } from "./IPageMessage.ts";
import type { IPageScript } from "./IPageScript.ts";
import { ServerAddress } from "./ServerAddress.ts";

/** How a script ends whose page went away before the answer. */
export const PageGone = "The page went away.";

/** The driver's end of the link to the page in front, over which it runs scripts there. See PageLinkScript.ts. */
export class PageLink {
    /** The server to which the pages connect. */
    private readonly _server: Server;

    /** What to call after each new page and each fault. */
    private readonly _listeners = new Set<() => void>();

    /** The scripts without an answer, by their numbers. */
    private readonly _open = new Map<number, PromiseWithResolvers<string>>();

    /** The faults that the pages told so far. */
    private readonly _faults: IPageFault[] = [];

    /** The stream to the page that connected last. */
    private _page: ServerResponse | null = null;

    /** The address of the server from which the page came that connected last. */
    private _origin: string | undefined;

    /** The addresses of the pages whose Safari ended. */
    private readonly _ended = new Set<string | undefined>();

    /** The number of pages so far. */
    private _pageCount = 0;

    /** The number of the last script. */
    private _number = 0;

    /** Takes pages from now on. */
    public constructor() {
        this._server = createServer((request, response) => {
            this.Serve(request, response).catch((error: unknown) => {
                // A page that goes away can break its last message off.
                if (!request.readableAborted) {
                    this.Take({ Fault: String(error) });
                }
            });
        });
    }

    /** The address to which the pages connect. */
    public get Address(): string {
        return ServerAddress(this._server);
    }

    /** Whether a page is there. */
    public get HasPage(): boolean {
        return this._page !== null;
    }

    /** How many pages connected so far. */
    public get PageCount(): number {
        return this._pageCount;
    }

    /** The faults that the pages told so far. */
    public get Faults(): readonly IPageFault[] {
        return this._faults;
    }

    /** Opens the port. */
    public async Open(): Promise<void> {
        await new Promise<void>(resolve => {
            this._server.listen(0, "127.0.0.1", resolve);
        });
    }

    /** Runs the body of an async function in the page and gives its answer. Fails while no page is there. */
    public Evaluate(body: string): Promise<string> {
        if (this._page === null) {
            return Promise.reject(new Error(PageGone));
        }

        const script: IPageScript = { Id: ++this._number, Body: body };
        const answer = Promise.withResolvers<string>();
        this._open.set(script.Id, answer);
        this._page.write(`data: ${JSON.stringify(script)}\n\n`);
        return answer.promise;
    }

    /** Calls the listener after each new page and each fault until the returned call. */
    public Follow(listener: () => void): () => void {
        this._listeners.add(listener);
        return () => {
            this._listeners.delete(listener);
        };
    }

    /** Leaves the page for good. A process of its Safari can outlive the program for a moment and connect again. */
    public Leave(): void {
        this._ended.add(this._origin);
        this._page?.end();
    }

    /** Closes the port and leaves the page. */
    public Close(): void {
        this._server.close();
        this._server.closeAllConnections();
    }

    /** Takes a new page or a message of one. */
    private async Serve(request: IncomingMessage, response: ServerResponse): Promise<void> {
        response.setHeader("Access-Control-Allow-Origin", "*");

        if (request.method === "GET" && this._ended.has(request.headers.origin)) {
            // With this status, no page connects again.
            response.writeHead(204).end();
            return;
        }

        if (request.method === "GET") {
            this._origin = request.headers.origin;
            this.Welcome(response);
            return;
        }

        const reader: IJsonReader<IPageMessage> = JSON;
        const message = reader.parse(await text(request));
        response.end();
        this.Take(message);
    }

    /** Sends the scripts to the new page from now on. */
    private Welcome(response: ServerResponse): void {
        response.writeHead(200, { "Content-Type": "text/event-stream", "Cache-Control": "no-store" });
        response.flushHeaders();
        this._page = response;
        this._pageCount++;
        this.EndScripts();
        response.on("close", () => {
            if (this._page === response) {
                this._page = null;
                this.EndScripts();
            }
        });
        this.Tell();
    }

    /** Fails the scripts without an answer, which the page took along when it went away. */
    private EndScripts(): void {
        this._open.forEach(answer => {
            answer.reject(new Error(PageGone));
        });
        this._open.clear();
    }

    /** Takes the message of a page. */
    private Take({ Id: id, Value: value, Error: error, Fault: fault }: IPageMessage): void {
        if (id === undefined) {
            this._faults.push({ Page: this._pageCount, Text: fault ?? "" });
            this.Tell();
            return;
        }

        const answer = this._open.get(id);
        this._open.delete(id);

        if (error === undefined) {
            answer?.resolve(value ?? "null");
        } else {
            answer?.reject(new Error(error));
        }
    }

    /** Calls the listeners. */
    private Tell(): void {
        this._listeners.forEach(listener => {
            listener();
        });
    }
}