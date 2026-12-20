import { ReportWriter } from "../Wire/ReportWriter.ts";
import { UpdateReader } from "../Wire/UpdateReader.ts";
import { DrawnNodes } from "./DrawnNodes.ts";
import type { IDrawing } from "./IDrawing.ts";
import { ApplyOperation, type OperationAppliers } from "./OperationAppliers.ts";

/**
 * Draws the updates of presentation into the DOM, each whole and in order, with one element for each node, and sends
 * presentation a report of each act of the user on a drawn node. Decides nothing that presentation decides.
 */
export class DomRenderer {
    /** The reader that checks each update and keeps the live nodes and the sequence of the last update. */
    private readonly _reader = new UpdateReader();

    /** The applier of each kind of operation. */
    private readonly _appliers: OperationAppliers;

    /** What the appliers draw with. */
    private readonly _drawing: IDrawing;

    /** Takes the element that holds the windows, the applier of each kind of operation and the sender of reports. */
    public constructor(mount: HTMLElement, appliers: OperationAppliers, send: (message: string) => void) {
        const writer = new ReportWriter();
        this._appliers = appliers;
        this._drawing = {
            Mount: mount,
            Nodes: new DrawnNodes(),
            Report(report) {
                send(writer.Write(report));
            },
        };
    }

    /**
     * Applies the update in the text of the update message to the DOM. Throws an InvalidMessageError before any change
     * when the update fails a check, is stale or skips an update.
     */
    public Apply(message: string): void {
        const update = this._reader.Read(message);
        update.Operations.forEach(operation => {
            ApplyOperation(this._appliers, operation.Kind, operation, this._drawing);
        });
    }
}