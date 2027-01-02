import type { IncomingMessage, ServerResponse } from "node:http";
import { text } from "node:stream/consumers";
import { FieldsOf, IsText, ValueOf } from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import { Within } from "../../host-questions/Within.ts";
import { LocalServer } from "../../web-server/LocalServer.ts";
import { Limits } from "../driver/Limits.ts";
import { Listeners } from "../driver/Listeners.ts";
import { OpenOrders } from "../driver/OpenOrders.ts";
import { ReadAnswer } from "../driver/ReadAnswer.ts";
import type { IPageScript } from "./IPageScript.ts";

/** The most milliseconds until the answer of a script, which can itself wait for as long as a load may take. */
const _answerLimit = Limits.Load + Limits.Step;

/** How a script ends whose page went away before the answer. */
export const PageGone = "The page went away.";

/** The driver's end of the link to the page in front, over which it runs scripts there. See PageLinkScript.ts. */
export class PageLink {
    /** The server to which the pages connect. */
    private readonly _server: LocalServer;

    /** What to call after each new page and each fault. */
    private readonly _listeners = new Listeners();

    /** The scripts without an answer. */
    private readonly _scripts = new OpenOrders();

    /** The errors that the pages told so far. */
    private readonly _faults: string[] = [];

    /** The stream to the page that connected last. */
    private _page: ServerResponse | null = null;

    /** The address of the server from which the page came that connected last. */
    private _origin: string | undefined;

    /** The addresses of the pages whose Safari ended. */
    private readonly _ended = new Set<string | undefined>();

    /** The number of pages so far. */
    private _pageCount = 0;

    /** Takes pages from now on. */
    public constructor() {
        this._server = new LocalServer((request, response) => {
            this.Serve(request, response).catch((error: unknown) => {
                // A page that goes away can break its last message off.
                if (!request.readableAborted) {
                    this.TakeFault(String(error));
                }
            });
        });
    }

    /** Whether a page is there. */
    public get HasPage(): boolean {
        return this._page !== null;
    }

    /** How many pages connected so far. */
    public get PageCount(): number {
        return this._pageCount;
    }

    /** The errors that the pages told so far. */
    public get Faults(): readonly string[] {
        return this._faults;
    }

    /** Opens the port, and gives the address to which the pages connect. */
    public Open(): Promise<string> {
        return this._server.Open();
    }

    /** Runs the body of an async function in the page and gives its answer. Fails while no page is there. */
    public Evaluate(body: string): Promise<string> {
        const { _page: page } = this;

        if (page === null) {
            return Promise.reject(new Error(PageGone));
        }

        return Within("the answer of the page", this._scripts.Add(number => {
            const script: IPageScript = { Id: number, Body: body };
            page.write(`data: ${JSON.stringify(script)}\n\n`);
        }), _answerLimit);
    }

    /** Calls the listener after each new page and each fault until the returned call. */
    public Follow(listener: () => void): () => void {
        return this._listeners.Follow(listener);
    }

    /** Leaves the page for good. A process of its Safari can outlive the program for a moment and connect again. */
    public Leave(): void {
        this._ended.add(this._origin);
        this._page?.end();
    }

    /** Closes the port and leaves the page. */
    public Close(): void {
        this._server.Close();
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

        const message = await text(request);
        response.end();
        this.Take(message);
    }

    /** Sends the scripts to the new page from now on. */
    private Welcome(response: ServerResponse): void {
        response.writeHead(200, { "Content-Type": "text/event-stream", "Cache-Control": "no-store" });
        response.flushHeaders();
        this._page = response;
        this._pageCount++;
        // A page takes the scripts along that it has not answered.
        this._scripts.Fail(new Error(PageGone));
        response.on("close", () => {
            if (this._page === response) {
                this._page = null;
                this._scripts.Fail(new Error(PageGone));
            }
        });
        this._listeners.Tell();
    }

    /** Takes the message of a page, an IPageMessage. Throws for one with a missing or a wrong field. */
    private Take(message: string): void {
        const value: unknown = JSON.parse(message);
        const fields = FieldsOf(value);

        if ("Fault" in fields) {
            this.TakeFault(ValueOf(fields, "Fault", IsText));
        } else {
            this._scripts.Take(ReadAnswer(fields));
        }
    }

    /** Takes an error of a page. */
    private TakeFault(fault: string): void {
        this._faults.push(fault);
        this._listeners.Tell();
    }
}