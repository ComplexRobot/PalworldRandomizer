import type { IJsonReader } from "../driver/IJsonReader.ts";
import { LookFor } from "../driver/Waits.ts";
import { PartOf, TextOf } from "./BrowserMessage.ts";

/** The name of the script world of the probe, which the app cannot see. */
const _world = "probe";

/** The answer to each request that was open when the browser ended. */
const _ended: Readonly<Record<string, unknown>> = { error: new Error("The browser ended.") };

/** What the browser says of a script world that a new page took along. */
const _gone = /context|navigated/iu;

/** The page of the app, over the protocol that WebView2 shares with Edge. */
export class BrowserPage {
    /** The connection. */
    private readonly _socket: WebSocket;

    /** What takes the answer to each open request, by its number. */
    private readonly _answers = new Map<number, (answer: unknown) => void>();

    /** The number of the last request. */
    private _number = 0;

    /** The number of the script world of the probe in the page, null between two pages. */
    private _probeWorld: number | null = null;

    /** The number of the script world of the app. */
    private _appWorld: number | null = null;

    /** Listens to the connection. */
    private constructor(socket: WebSocket) {
        this._socket = socket;
        socket.addEventListener("message", ({ data }) => {
            const reader: IJsonReader<unknown> = JSON;
            this.Take(reader.parse(String(data)));
        });
        socket.addEventListener("close", () => {
            this._answers.forEach(take => {
                take(_ended);
            });
        });
    }

    /** Connects to the page at the address, and adds the script to it now and after each load. */
    public static async Open(address: string, script: string): Promise<BrowserPage> {
        const socket = new WebSocket(address);
        await new Promise((resolve, reject) => {
            socket.addEventListener("open", resolve, { once: true });
            socket.addEventListener("error", reject, { once: true });
        });
        const page = new BrowserPage(socket);
        await Promise.all([page.Ask("Page.enable"), page.Ask("Runtime.enable"),
            page.Ask("Page.addScriptToEvaluateOnNewDocument", { source: script, worldName: _world })]);
        const tree = await page.Ask("Page.getFrameTree");
        const made = await page.Ask("Page.createIsolatedWorld",
            { frameId: TextOf(tree, "result", "frameTree", "frame", "id"), worldName: _world });
        await page.Ask("Runtime.evaluate",
            { expression: script, contextId: PartOf(made, "result", "executionContextId") });
        return page;
    }

    /** Ends the connection. */
    public Close(): void {
        this._socket.close();
    }

    /** Runs the body of an async function for the probe or among the scripts of the app, and gives its answer. */
    public async Evaluate(script: string, isInApp: boolean): Promise<string> {
        for (;;) {
            const world = await LookFor("a script world of the page",
                () => isInApp ? this._appWorld : this._probeWorld);
            const answer = await this.Ask("Runtime.evaluate", { expression: `(async () => { ${script} })()`,
                contextId: world, awaitPromise: true, returnByValue: true, allowUnsafeEvalBlockedByCSP: false });
            const fault = PartOf(answer, "result", "exceptionDetails");

            if (fault !== undefined) {
                throw new Error(TextOf(fault, "exception", "description") || TextOf(fault, "text"));
            }

            const problem = TextOf(answer, "error", "message");

            if (problem === "") {
                return TextOf(answer, "result", "result", "value");
            }

            // A script that a new page cut off runs again in that page.
            if (!_gone.test(problem)) {
                throw new Error(problem);
            }
        }
    }

    /** Sends the request, and gives the answer. */
    private Ask(method: string, values: Readonly<Record<string, unknown>> = {}): Promise<unknown> {
        const { promise, resolve } = Promise.withResolvers<unknown>();
        this._number++;
        this._answers.set(this._number, resolve);
        const request: Readonly<Record<string, unknown>> = { id: this._number, method, params: values };
        this._socket.send(JSON.stringify(request));
        return promise;
    }

    /** Takes an answer, or an event that tells of a script world. */
    private Take(message: unknown): void {
        const number = PartOf(message, "id");

        if (typeof number === "number") {
            this._answers.get(number)?.(message);
            this._answers.delete(number);
            return;
        }

        const method = TextOf(message, "method");

        if (method === "Runtime.executionContextCreated") {
            this.TakeWorld(PartOf(message, "params", "context"));
        } else if (method === "Runtime.executionContextsCleared") {
            this._probeWorld = null;
            this._appWorld = null;
        }
    }

    /** Notes the number of a script world that the page got. */
    private TakeWorld(world: unknown): void {
        const number = PartOf(world, "id");

        if (typeof number !== "number") {
            return;
        }

        if (PartOf(world, "auxData", "isDefault") === true) {
            this._appWorld = number;
        } else if (TextOf(world, "name") === _world) {
            this._probeWorld = number;
        }
    }
}