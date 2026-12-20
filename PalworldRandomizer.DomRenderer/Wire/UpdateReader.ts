import { InvalidMessageError } from "./InvalidMessageError.ts";
import { NodeLedger } from "./NodeLedger.ts";
import { type Operation, OperationCheck } from "./UpdateOperations.ts";
import {
    Exactly, type FieldCheck, ListOf, MessagePlace, ObjectOf, ParseMessage, PositiveInteger,
} from "./WireChecks.ts";
import { WireVersion } from "./WireProtocol.ts";

/** An update that passed every check, with its operations in the order in which a renderer applies them. */
export interface IUpdate {
    /** The number of the update among the updates that presentation sent, one higher than that of the update before. */
    readonly Sequence: number;

    /** The operations, in their order. */
    readonly Operations: readonly Operation[];
}

/** Reads the updates that presentation sends a renderer, whole and in order, and keeps the live nodes they leave. */
export class UpdateReader {
    /** The live nodes that the updates read so far left. */
    private _ledger = NodeLedger.Empty();

    /** The sequence of the last update read, 0 before the first. */
    private _lastSequence = 0;

    /** The update in the text of an update message that passed every check. A failing message changes nothing. */
    public Read(message: string): IUpdate {
        const ledger = this._ledger.Copy();
        const update = ObjectOf({
            Kind: Exactly("Update"),
            Version: Exactly(WireVersion),
            Sequence: NextSequence(this._lastSequence + 1),
            Operations: ListOf(OperationCheck(ledger)),
        })(ParseMessage(message), MessagePlace);
        this._ledger = ledger;
        this._lastSequence = update.Sequence;
        return { Sequence: update.Sequence, Operations: update.Operations };
    }
}

/** The check of the sequence of an update, which must be the expected one, neither stale nor past a missed update. */
function NextSequence(expected: number): FieldCheck<number> {
    return (value, place) => {
        const sequence = PositiveInteger(value, place);

        if (sequence !== expected) {
            const fault = sequence < expected ? "is stale" : "skips an update";
            throw new InvalidMessageError(`Update ${String(sequence)} ${fault}, the next is ${String(expected)}`);
        }

        return sequence;
    };
}