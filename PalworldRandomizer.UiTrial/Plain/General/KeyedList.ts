/** A row of a list that keeps its element while its key stays. */
export interface IRow<Item> {
    /** The element of the row. */
    readonly element: HTMLElement;

    /** Shows the item. */
    Update(item: Item): void;

    /** Ends the row. */
    Close(): void;
}

/** Shows items as rows in their order and keeps the element of each key, so that it keeps the focus. */
export class KeyedList<Item> {
    /** The rows by their keys. */
    private readonly _rows = new Map<string, IRow<Item>>();

    /** The element that holds the rows. */
    private readonly _parent: HTMLElement;

    /** Makes the row of an item. */
    private readonly _make: (item: Item) => IRow<Item>;

    /** Holds the rows in the parent. */
    public constructor(parent: HTMLElement, make: (item: Item) => IRow<Item>) {
        this._parent = parent;
        this._make = make;
    }

    /** Shows the items, each under its key. */
    public Show(items: readonly (readonly [string, Item])[]): void {
        const keys = new Set(items.map(([key]) => key));

        for (const [key, row] of this._rows) {
            if (!keys.has(key)) {
                row.Close();
                row.element.remove();
                this._rows.delete(key);
            }
        }

        let next = this._parent.firstElementChild;

        for (const [key, item] of items) {
            const row = this._rows.get(key) ?? this._make(item);
            this._rows.set(key, row);

            if (row.element === next) {
                next = next.nextElementSibling;
            } else {
                this._parent.insertBefore(row.element, next);
            }

            row.Update(item);
        }
    }

    /** Ends every row. */
    public Close(): void {
        this.Show([]);
    }
}
