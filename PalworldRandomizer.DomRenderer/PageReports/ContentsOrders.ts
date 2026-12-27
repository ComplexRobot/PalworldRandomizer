import type { IContentsState } from "./IContentsState.ts";
import type { PageContents } from "./PageContents.ts";

/**
 * An order of the tests: to tell the state of their contents, and to put them first into a place that it names, or to
 * tell the state of the page.
 */
interface IContentsOrder {
    /** The number of the order, which is higher than that of each order before it. */
    readonly Number: number;

    /** The name of the contents, or null in an order to tell the state of the page. */
    readonly Name: string | null;

    /** The selector of the element that gets the contents, or null when they are in the page already. */
    readonly Place: string | null;

    /** Whether the box of new contents grows with its width. */
    readonly Grows: boolean;
}

/** The order in the text, which must be a JSON object. */
function ParsedOrder(text: string): IContentsOrder {
    const order: unknown = JSON.parse(text);

    if (typeof order === "object" && order !== null && "Number" in order && typeof order.Number === "number"
        && "Name" in order && (order.Name === null || typeof order.Name === "string")
        && "Place" in order && (order.Place === null || typeof order.Place === "string")
        && "Grows" in order && typeof order.Grows === "boolean") {
        return { Number: order.Number, Name: order.Name, Place: order.Place, Grows: order.Grows };
    }

    throw new Error(`The test server gave a text that is no order: ${text}`);
}

/** Carries out the orders of the tests about the contents that they bring into the page and about the page itself. */
export class ContentsOrders {
    /** The contents in the page. */
    private readonly _contents: PageContents;

    /** Takes the number of an order that was carried out, and the state of its contents after it. */
    private readonly _answer: (order: number, state: IContentsState) => void;

    /** Tells the state of the page as the answer to the order of the number. */
    private readonly _tellState: (order: number) => void;

    /** The number of the last order that the page got. */
    private _last = 0;

    /** Carries out orders about the contents and answers each through the first call, and the others by the second. */
    public constructor(contents: PageContents, answer: (order: number, state: IContentsState) => void,
        tellState: (order: number) => void) {
        this._contents = contents;
        this._answer = answer;
        this._tellState = tellState;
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

        if (order.Name === null) {
            this._tellState(order.Number);
            return;
        }

        if (order.Place !== null) {
            this._contents.Put(order.Place, order.Name, order.Grows);
        }

        this._answer(order.Number, this._contents.StateOf(order.Name));
    }
}