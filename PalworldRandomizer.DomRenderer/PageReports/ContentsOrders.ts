import type { IContentsState } from "./IContentsState.ts";
import type { PageContents } from "./PageContents.ts";

/** An order of the tests: to tell the state of their contents, and to put them first into a place that it names. */
interface IContentsOrder {
    /** The number of the order, which is higher than that of each order before it. */
    readonly Number: number;

    /** The name of the contents. */
    readonly Name: string;

    /** The selector of the element that gets the contents, or null when they are in the page already. */
    readonly Place: string | null;
}

/** The order in the text, which must be a JSON object. */
function ParsedOrder(text: string): IContentsOrder {
    const order: unknown = JSON.parse(text);

    if (typeof order === "object" && order !== null && "Number" in order && typeof order.Number === "number"
        && "Name" in order && typeof order.Name === "string"
        && "Place" in order && (order.Place === null || typeof order.Place === "string")) {
        return { Number: order.Number, Name: order.Name, Place: order.Place };
    }

    throw new Error(`The test server gave a text that is no order: ${text}`);
}

/** Carries out the orders of the tests about the contents that they bring into the page. */
export class ContentsOrders {
    /** The contents in the page. */
    private readonly _contents: PageContents;

    /** Takes the number of an order that was carried out, and the state of its contents after it. */
    private readonly _answer: (order: number, state: IContentsState) => void;

    /** The number of the last order that the page got. */
    private _last = 0;

    /** Carries out orders about the contents, and answers each through the call. */
    public constructor(contents: PageContents, answer: (order: number, state: IContentsState) => void) {
        this._contents = contents;
        this._answer = answer;
    }

    /**
     * Carries out the order in the text, if the text holds one and the page did not get it before: the test server
     * gives an order until it has the answer.
     */
    public CarryOut(text: string): void {
        if (text === "") {
            return;
        }

        const order = ParsedOrder(text);

        if (order.Number <= this._last) {
            return;
        }

        this._last = order.Number;

        if (order.Place !== null) {
            this._contents.Put(order.Place, order.Name);
        }

        this._answer(order.Number, this._contents.StateOf(order.Name));
    }
}