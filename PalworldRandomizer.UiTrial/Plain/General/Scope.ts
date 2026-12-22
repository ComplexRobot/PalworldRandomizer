/** The things to undo when a part of the page closes. */
export class Scope {
    /** What undoes each thing. */
    private readonly _undo: (() => void)[] = [];

    /** Whether the part has closed. */
    private _closed = false;

    /** Keeps the call for the end, or makes it at once when the part has closed. */
    public Add(undo: () => void): void {
        if (this._closed) {
            undo();
        } else {
            this._undo.push(undo);
        }
    }

    /** Undoes everything, the last thing first. */
    public Close(): void {
        this._closed = true;
        this._undo.splice(0).reverse().forEach(undo => {
            undo();
        });
    }
}
