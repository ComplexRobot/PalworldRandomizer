import { InvalidMessageError } from "./InvalidMessageError.ts";
import { type FieldCheck, ListOf, PositiveInteger } from "./WireChecks.ts";

/** The shapes of the nodes of a renderer, each named by the operation that makes it, without the prefix Make. */
export const NodeShapes = [
    "Window", "Container", "Text", "Symbol", "Picture", "Button", "PopUpList", "ListRow", "PopUp", "TextBox", "Strip",
    "StripEntry",
] as const;

/** A shape of a node of a renderer. */
export type NodeShape = (typeof NodeShapes)[number];

/** The live nodes of a renderer by number, each with its shape, and the highest number that a node was made with. */
export class NodeLedger {
    /** The shape of each live node, by its number. */
    private readonly _shapes: Map<number, NodeShape>;

    /** The highest number that a node was made with, 0 before the first. */
    private _highest: number;

    /** Takes the shapes of the live nodes and the highest number that a node was made with. */
    private constructor(shapes: ReadonlyMap<number, NodeShape>, highest: number) {
        this._shapes = new Map(shapes);
        this._highest = highest;
    }

    /** The ledger of a renderer that made no node yet. */
    public static Empty(): NodeLedger {
        return new NodeLedger(new Map(), 0);
    }

    /** A copy of this ledger, which the checks of an update change until the whole update passed them. */
    public Copy(): NodeLedger {
        return new NodeLedger(this._shapes, this._highest);
    }

    /** The check of a node that an operation makes in the shape, whose number is higher than that of every other. */
    public Made(shape: NodeShape): FieldCheck<number> {
        return (value, place) => {
            const node = PositiveInteger(value, place);

            if (node <= this._highest) {
                throw new InvalidMessageError(
                    `${place} makes node ${String(node)}, which is not above node ${String(this._highest)}`);
            }

            this._highest = node;
            this._shapes.set(node, shape);
            return node;
        };
    }

    /** The check of a live node in one of the shapes. */
    public Live(shapes: readonly NodeShape[]): FieldCheck<number> {
        return (value, place) => {
            const node = PositiveInteger(value, place);
            const shape = this._shapes.get(node);

            if (shape === undefined || !shapes.includes(shape)) {
                const expected = shapes.join(" or ");
                throw new InvalidMessageError(`${place} names node ${String(node)}, which is no live ${expected}`);
            }

            return node;
        };
    }

    /** The check of a list of live nodes, which each leave the ledger, so that no later check finds them live. */
    public Discarded(): FieldCheck<readonly number[]> {
        const live = this.Live(NodeShapes);
        return ListOf((value, place) => {
            const node = live(value, place);
            this._shapes.delete(node);
            return node;
        });
    }
}