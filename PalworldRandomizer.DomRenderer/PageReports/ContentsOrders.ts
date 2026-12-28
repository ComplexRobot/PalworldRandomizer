import type { IAppOrders } from "./IAppOrders.ts";
import type { IContentsState } from "./IContentsState.ts";
import type { PageContents } from "./PageContents.ts";

/** What every order of the tests holds. */
interface INumberedOrder {
    /** The number of the order, which is higher than that of each order before it. */
    readonly Number: number;
}

/** An order to put new contents into the page and to tell their state. */
interface IPutOrder extends INumberedOrder {
    /** The kind of the order. */
    readonly Kind: "Put";

    /** The name of the contents. */
    readonly Name: string;

    /** The selector of the element that gets the contents. */
    readonly Selector: string;

    /** Whether the box of the contents grows with its width. */
    readonly Grows: boolean;
}

/** An order to tell the state of contents that are in the page already. */
interface IReadOrder extends INumberedOrder {
    /** The kind of the order. */
    readonly Kind: "Read";

    /** The name of the contents. */
    readonly Name: string;
}

/** An order to tell the state of the page. */
interface IStateOrder extends INumberedOrder {
    /** The kind of the order. */
    readonly Kind: "State";
}

/** An order to tell the state of a control of the app. */
interface IControlOrder extends INumberedOrder {
    /** The kind of the order. */
    readonly Kind: "Control";

    /** The name of the control. */
    readonly Name: string;
}

/** An order to put a text into the local storage of the page. */
interface ISaveOrder extends INumberedOrder {
    /** The kind of the order. */
    readonly Kind: "Save";

    /** The name of the entry. */
    readonly Name: string;

    /** The text. */
    readonly Text: string;
}

/** An order of the tests, with its kind in the field Kind. */
type Order = IPutOrder | IReadOrder | IStateOrder | IControlOrder | ISaveOrder;

/** The order in the text, which must be a JSON object with the fields of its kind. */
function ParsedOrder(text: string): Order {
    const order: unknown = JSON.parse(text);

    if (typeof order === "object" && order !== null && "Kind" in order
        && "Number" in order && typeof order.Number === "number") {
        if (order.Kind === "State") {
            return { Kind: "State", Number: order.Number };
        }

        if ("Name" in order && typeof order.Name === "string") {
            if (order.Kind === "Read" || order.Kind === "Control") {
                return { Kind: order.Kind, Number: order.Number, Name: order.Name };
            }

            if (order.Kind === "Save" && "Text" in order && typeof order.Text === "string") {
                return { Kind: "Save", Number: order.Number, Name: order.Name, Text: order.Text };
            }

            if (order.Kind === "Put" && "Selector" in order && typeof order.Selector === "string"
                && "Grows" in order && typeof order.Grows === "boolean") {
                return {
                    Kind: "Put",
                    Number: order.Number,
                    Name: order.Name,
                    Selector: order.Selector,
                    Grows: order.Grows,
                };
            }
        }
    }

    throw new Error(`The test server gave a text that is no order: ${text}`);
}

/** Hands each order of the tests to what carries it out: the contents that they bring into the page, or the app. */
export class ContentsOrders {
    /** The contents in the page. */
    private readonly _contents: PageContents;

    /** Takes the number of an order that was carried out, and the state of its contents after it. */
    private readonly _answer: (order: number, state: IContentsState) => void;

    /** Tells the state of the page as the answer to the order of the number. */
    private readonly _tellState: (order: number) => void;

    /** Carries out the orders about the app. */
    private readonly _app: IAppOrders;

    /** The number of the last order that the page got. */
    private _last = 0;

    /**
     * Carries out orders about the contents and answers each through the first call, those for the state of the page by
     * the second and the others by the app.
     */
    public constructor(contents: PageContents, answer: (order: number, state: IContentsState) => void,
        tellState: (order: number) => void, app: IAppOrders) {
        this._contents = contents;
        this._answer = answer;
        this._tellState = tellState;
        this._app = app;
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

        switch (order.Kind) {
            case "Put":
                this._contents.Put(order.Selector, order.Name, order.Grows);
                this.TellContents(order);
                break;
            case "Read":
                this.TellContents(order);
                break;
            case "State":
                this._tellState(order.Number);
                break;
            case "Control":
                this._app.TellControl(order.Number, order.Name);
                break;
            case "Save":
                this._app.SaveText(order.Number, order.Name, order.Text);
                break;
        }
    }

    /** Answers the order with the state of its contents. */
    private TellContents(order: IPutOrder | IReadOrder): void {
        this._answer(order.Number, this._contents.StateOf(order.Name));
    }
}