import { LookFor } from "../driver/Waits.ts";
import { PartOf, TextOf } from "./BrowserMessage.ts";

/** The name of the script world of the probe, which the app cannot see. */
const _world = "probe";

/** The answer to each request that was open when the browser ended. */
const _ended: Readonly<Record<string, unknown>> = { error: new Error("The browser ended.") };

/** What the browser says of a script world or a frame that a new page took along. */
const _gone = /context|navigated|No frame for given id found/iu;

/** Passes over the error of a script whose page went away for a new one, and throws any other. */
function IgnoreGonePage(error: unknown): void {
    if (!(error instanceof Error && _gone.test(error.message))) {
        throw error;
    }
}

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
            const message: unknown = JSON.parse(String(data));
            this.Take(message);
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
        // A new page that comes meanwhile gets the script at its load.
        await page.RunInProbeWorld(script).catch(IgnoreGonePage);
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
                contextId: world, awaitPromise: true, returnByValue: true, allowUnsafeEvalBlockedByCSP: false })
                .catch(IgnoreGonePage);

            // A script that a new page cut off runs again in that page.
            if (answer === undefined) {
                continue;
            }

            const fault = PartOf(answer, "result", "exceptionDetails");

            if (fault !== undefined) {
                throw new Error(TextOf(fault, "exception", "description") || TextOf(fault, "text"));
            }

            return TextOf(answer, "result", "result", "value");
        }
    }

    /** Runs the script in the script world of the probe in the page that is open. */
    private async RunInProbeWorld(script: string): Promise<void> {
        const tree = await this.Ask("Page.getFrameTree");
        const made = await this.Ask("Page.createIsolatedWorld",
            { frameId: TextOf(tree, "result", "frameTree", "frame", "id"), worldName: _world });
        await this.Ask("Runtime.evaluate",
            { expression: script, contextId: PartOf(made, "result", "executionContextId") });
    }

    /** Sends the request, and gives the answer. Fails with the error that the browser answers with. */
    private async Ask(method: string, values: Readonly<Record<string, unknown>> = {}): Promise<unknown> {
        const { promise, resolve } = Promise.withResolvers<unknown>();
        this._number++;
        this._answers.set(this._number, resolve);
        const request: Readonly<Record<string, unknown>> = { id: this._number, method, params: values };
        this._socket.send(JSON.stringify(request));
        const answer = await promise;

        if (PartOf(answer, "error") !== undefined) {
            throw new Error(`${method}: ${TextOf(answer, "error", "message")}`);
        }

        return answer;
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