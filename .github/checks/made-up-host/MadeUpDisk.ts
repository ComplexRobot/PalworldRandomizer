import type { MadeUpItem } from "./MadeUpItem.ts";

/** The files and folders outside of the app, which a test changes and the host looks at. */
export class MadeUpDisk {
    /** What lies at each path. */
    private readonly _items: Map<string, MadeUpItem>;

    /** Starts with the items by their paths. */
    public constructor(items: Readonly<Record<string, MadeUpItem>>) {
        this._items = new Map(Object.entries(items));
    }

    /** What lies at the path, or null when nothing does. */
    public ItemAt(path: string): MadeUpItem | null {
        return this._items.get(path) ?? null;
    }

    /** Puts the item at the path, in the place of what lies there. */
    public Put(path: string, item: MadeUpItem): void {
        this._items.set(path, item);
    }

    /** Removes what lies at the path. */
    public Remove(path: string): void {
        this._items.delete(path);
    }
}