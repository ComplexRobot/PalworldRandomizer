/** The answer to an order. */
interface IOrderAnswer {
    /** The number of the order. */
    readonly Id: number;

    /** What the order gave, missing when that is nothing. */
    readonly Value?: string;

    /** Why the order failed, missing when it did not. */
    readonly Error?: string;
}

/** The orders to a program or to a page that wait for their answers, by their numbers. */
export class OpenOrders {
    /** The orders without an answer. */
    private readonly _open = new Map<number, PromiseWithResolvers<string>>();

    /** The number of the last order. */
    private _number = 0;

    /** Why nothing takes an order any more, or null while something does. */
    private _end: Error | null = null;

    /** Has the function send an order with a new number, and gives the answer to it. */
    public Add(send: (number: number) => void): Promise<string> {
        if (this._end !== null) {
            return Promise.reject(this._end);
        }

        const answer = Promise.withResolvers<string>();
        this._open.set(++this._number, answer);
        send(this._number);
        return answer.promise;
    }

    /** Hands the answer to its order. */
    public Take({ Id: id, Value: value, Error: error }: IOrderAnswer): void {
        const answer = this._open.get(id);
        this._open.delete(id);

        if (error === undefined) {
            answer?.resolve(value ?? "null");
        } else {
            answer?.reject(new Error(error));
        }
    }

    /** Fails each open order with the error. */
    public Fail(error: Error): void {
        this._open.forEach(answer => {
            answer.reject(error);
        });
        this._open.clear();
    }

    /** Fails each open order and each later one with the error. */
    public End(error: Error): void {
        this._end = error;
        this.Fail(error);
    }
}