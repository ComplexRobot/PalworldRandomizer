import type { IAppOrders } from "./IAppOrders.ts";
import type { IContentsState } from "./IContentsState.ts";
import type { PageContents } from "./PageContents.ts";

/** The fields of an order of the tests, each of which is checked when it is read. */
class OrderFields {
    /** The text that holds the order. */
    private readonly _text: string;

    /** The value in the text, which is an object when the text holds an order. */
    private readonly _order: unknown;

    /** Reads the text, which must be JSON. */
    public constructor(text: string) {
        this._text = text;
        this._order = JSON.parse(text);
    }

    /** The number in the field. */
    public NumberOf(field: string): number {
        const value = this.ValueOf(field);

        if (typeof value !== "number") {
            throw this.Refusal();
        }

        return value;
    }

    /** The text in the field. */
    public TextOf(field: string): string {
        const value = this.ValueOf(field);

        if (typeof value !== "string") {
            throw this.Refusal();
        }

        return value;
    }

    /** Whether the field holds true and not false. */
    public FlagOf(field: string): boolean {
        const value = this.ValueOf(field);

        if (typeof value !== "boolean") {
            throw this.Refusal();
        }

        return value;
    }

    /** The error that the text holds no order. */
    public Refusal(): Error {
        return new Error(`The test server gave a text that is no order: ${this._text}`);
    }

    /** The value in the field, or undefined without one. */
    private ValueOf(field: string): unknown {
        const order = this._order;
        return typeof order === "object" && order !== null ? Reflect.get(order, field) : undefined;
    }
}

/** Reads the fields of an order of one kind, which has the number, and returns what carries the order out. */
type OrderReader = (number: number, order: OrderFields) => () => void;

/**
 * The reader of each kind of order, by the name of the kind. The constructor of OrderDispatcher tells
 * what the calls do.
 */
function OrderReaders(contents: PageContents, answer: (order: number, state: IContentsState) => void,
    tellState: (order: number) => void, app: IAppOrders): Readonly<Record<string, OrderReader>> {
    return {
        /** Puts new contents into the page and tells their state. Their box can grow with its width. */
        Put(number, order) {
            const name = order.TextOf("Name");
            const selector = order.TextOf("Selector");
            const grows = order.FlagOf("Grows");
            return () => {
                contents.Put(selector, name, grows);
                answer(number, contents.StateOf(name));
            };
        },

        /** Tells the state of contents that are in the page already. */
        Read(number, order) {
            const name = order.TextOf("Name");
            return () => {
                answer(number, contents.StateOf(name));
            };
        },

        /** Tells the state of the page. */
        State(number) {
            return () => {
                tellState(number);
            };
        },

        /** Tells the state of a control of the app. */
        Control(number, order) {
            const name = order.TextOf("Name");
            return () => {
                app.TellControl(number, name);
            };
        },

        /** Puts a text into the entry of the name in the local storage of the page. */
        Save(number, order) {
            const name = order.TextOf("Name");
            const text = order.TextOf("Text");
            return () => {
                app.SaveText(number, name, text);
            };
        },
    };
}

/** Hands each order of the tests to what carries it out: the contents that they bring into the page, or the app. */
export class OrderDispatcher {
    /** The reader of each kind of order, by the name of the kind. */
    private readonly _readers: ReadonlyMap<string, OrderReader>;

    /** The number of the last order that the page got. */
    private _last = 0;

    /**
     * Carries out orders about the contents and answers each through the first call, those for the state of the page by
     * the second and the others by the app.
     */
    public constructor(contents: PageContents, answer: (order: number, state: IContentsState) => void,
        tellState: (order: number) => void, app: IAppOrders) {
        this._readers = new Map(Object.entries(OrderReaders(contents, answer, tellState, app)));
    }

    /**
     * Carries out the order in the text, if the text holds one and the page did not get it before: the test server
     * gives an order until it has the answer. A text that is no order fails before the page notes its number.
     */
    public CarryOut(text: string): void {
        if (text === "") {
            return;
        }

        const order = new OrderFields(text);
        const number = order.NumberOf("Number");
        const read = this._readers.get(order.TextOf("Kind"));

        if (read === undefined) {
            throw order.Refusal();
        }

        const carryOut = read(number, order);

        if (number > this._last) {
            this._last = number;
            carryOut();
        }
    }
}