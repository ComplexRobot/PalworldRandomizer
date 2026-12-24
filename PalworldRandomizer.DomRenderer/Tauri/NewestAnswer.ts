/**
 * A question to the system that goes out again after each change. The answers can arrive in another order than their
 * questions went out, so an answer counts only while no later question has gone out.
 */
export class NewestAnswer<Answer> {
    /** Asks the question. */
    private readonly _ask: () => Promise<Answer>;

    /** Takes each answer that counts, or null after the end. */
    private _take: ((answer: Answer) => void) | null;

    /** The number of times that the question went out. */
    private _asked = 0;

    /** Keeps the question and what takes its answers. */
    public constructor(ask: () => Promise<Answer>, take: (answer: Answer) => void) {
        this._ask = ask;
        this._take = take;
    }

    /** Asks the question now. Settles once the answer is taken or dropped, and fails when the question fails. */
    public async Ask(): Promise<void> {
        this._asked++;
        const asked = this._asked;
        const answer = await this._ask();

        if (asked === this._asked) {
            this._take?.(answer);
        }
    }

    /** Drops every answer from now on. */
    public End(): void {
        this._take = null;
    }
}