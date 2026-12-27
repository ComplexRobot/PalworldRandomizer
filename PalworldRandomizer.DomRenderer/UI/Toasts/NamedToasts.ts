import type { IToastCommands } from "./IToastCommands.ts";
import type { IToastContent } from "./IToastContent.ts";

/** Toasts that each have a name, of which one shows for each name at a time. */
export class NamedToasts<Name extends string> {
    /** The toasts of the window. */
    private readonly _toasts: IToastCommands;

    /** The number of the last toast of each name. */
    private readonly _ids = new Map<Name, number>();

    /** Keeps the toasts of the window. */
    public constructor(toasts: IToastCommands) {
        this._toasts = toasts;
    }

    /** Shows a new toast in place of the one of the name, so that the user sees it also after closing that one. */
    public Show(name: Name, content: IToastContent): void {
        this.Close(name);
        this._ids.set(name, this._toasts.Show(content));
    }

    /** Gives the toast of the name other content. Does nothing when the user closed it or none was shown. */
    public Replace(name: Name, content: IToastContent): void {
        const id = this._ids.get(name);

        if (id !== undefined) {
            this._toasts.Replace(id, content);
        }
    }

    /** Closes the toast of the name, if it shows. */
    public Close(name: Name): void {
        const id = this._ids.get(name);

        if (id !== undefined) {
            this._toasts.Close(id);
            this._ids.delete(name);
        }
    }
}