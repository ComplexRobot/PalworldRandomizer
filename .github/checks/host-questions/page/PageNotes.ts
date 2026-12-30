import { NotedToasts } from "./NotedToasts.ts";

/** What the call of the host holds with which the page answers that it still runs. */
const _answer = "\"event\":\"PageAnswered\"";

/** The answer that gets lost. The first one tells the host that the UI shows. */
const _lost = 2;

/** What the web view does with the page of a real host, noted from the start of the questions. */
export class PageNotes {
    /** The toasts that the host shows. */
    public readonly Toasts = new NotedToasts();

    /** What the policy of the page blocked: each directive with the kind of the address. */
    private readonly _blocked: string[] = [];

    /** The number of the answers of the page to the host. */
    private _answers = 0;

    /** Notes each thing that the policy blocks from now on. */
    public constructor() {
        addEventListener("securitypolicyviolation", event => {
            this._blocked.push(`${event.effectiveDirective} ${event.blockedURI}`);
        });
    }

    /** What the policy blocked, in alphabetical order. */
    public get Blocked(): readonly string[] {
        return this._blocked.toSorted();
    }

    /** Whether the page has answered the host again after the lost answer. */
    public get HasAnsweredAgain(): boolean {
        return this._answers > _lost;
    }

    /** Has the second answer of the page to the host get lost, as if the web view never sent it. */
    public LoseAnswer(): void {
        const send = globalThis.fetch;

        globalThis.fetch = (address, options) => {
            const isAnswer = typeof options?.body === "string" && options.body.includes(_answer);
            this._answers += isAnswer ? 1 : 0;
            return isAnswer && this._answers === _lost ? new Promise(() => undefined) : send(address, options);
        };
    }
}