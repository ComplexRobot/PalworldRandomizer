/** A drawn node: its one element and the element that holds the nodes it shows in a list. */
interface IDrawnNode {
    /** The element of the node. */
    readonly Element: HTMLElement;

    /** The element that holds the children or the entries of the node, the element of the node but in a tab strip. */
    readonly Holder: HTMLElement;
}

/** A drawn node with the removers of the listeners that the renderer put on its element. */
interface IListenedNode extends IDrawnNode {
    /** The removers of the listeners, each of which takes one listener off the element. */
    readonly Removers: (() => void)[];
}

/** The live drawn nodes of a renderer by number. A discarded node leaves the document, its listeners and this list. */
export class DrawnNodes {
    /** Each live drawn node by its number. */
    private readonly _nodes = new Map<number, IListenedNode>();

    /** Adds the node with its element and the element that holds the nodes it shows in a list. */
    public Add(node: number, element: HTMLElement, holder: HTMLElement): void {
        this._nodes.set(node, { Element: element, Holder: holder, Removers: [] });
    }

    /** The live drawn node. */
    public Get(node: number): IDrawnNode {
        return this.Listened(node);
    }

    /** Puts the listener of events of the type on the element of the node, until the node is discarded. */
    public Listen<Type extends keyof HTMLElementEventMap>(node: number, type: Type,
        listener: (event: HTMLElementEventMap[Type]) => void): void {
        const drawn = this.Listened(node);
        drawn.Element.addEventListener(type, listener);
        drawn.Removers.push(() => {
            drawn.Element.removeEventListener(type, listener);
        });
    }

    /** Takes the listeners off the element of the node and the element out of the document, and forgets the node. */
    public Discard(node: number): void {
        const drawn = this.Listened(node);
        drawn.Removers.forEach(remove => {
            remove();
        });
        drawn.Element.remove();
        this._nodes.delete(node);
    }

    /** The live drawn node with the removers of its listeners. */
    private Listened(node: number): IListenedNode {
        const drawn = this._nodes.get(node);

        if (drawn === undefined) {
            throw new Error(`Node ${String(node)} is not drawn`);
        }

        return drawn;
    }
}