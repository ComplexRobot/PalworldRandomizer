import { UnfinishedTry } from "../../test-report/Deadline.ts";

/** One try of a check. A failure can come after its end, also during a later try, and still belongs to this one. */
export class CheckTry {
    /** The name of the check. */
    public readonly Name: string;

    /** What failed so far. */
    private readonly _failures: string[] = [];

    /** Whether the try ran to its end. */
    private _isOver = false;

    /** Begins a try of the check of the name. */
    public constructor(name: string) {
        this.Name = name;
    }

    /** What failed so far, or null when nothing did. */
    public get Outcome(): string | null {
        return this._failures.length === 0 ? null : this._failures.join("\n");
    }

    /** What the report says of the try, which can still run. */
    public get Result(): string | null {
        return this.Outcome ?? (this._isOver ? null : UnfinishedTry);
    }

    /** Makes this a failed try. */
    public Fail(failure: string): void {
        this._failures.push(failure);
    }

    /** Notes that the try ran to its end. */
    public End(): void {
        this._isOver = true;
    }
}