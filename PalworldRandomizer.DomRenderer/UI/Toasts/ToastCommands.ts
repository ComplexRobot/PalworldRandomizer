import { createStore, type StoreApi } from "zustand/vanilla";
import type { IToastCommands } from "./IToastCommands.ts";
import type { IToastContent } from "./IToastContent.ts";
import type { IToastState } from "./IToastState.ts";

/** The most toasts on the screen at once. */
export const MostToasts = 10;

/** The milliseconds for which a toast that is not important stays on the screen. */
export const MinorToastMilliseconds = 5_000;

/** The toasts of one window. */
export class ToastCommands implements IToastCommands {
    /** The state of the toasts. */
    private readonly _store: StoreApi<IToastState> = createStore<IToastState>(() => ({ Toasts: [], NextId: 1 }));

    /** The state of the toasts, which only the commands change. */
    public get State(): IToastCommands["State"] {
        return this._store;
    }

    /**
     * Shows a toast below the others, returns its number and closes the oldest one that does not stay open when they
     * are more than MostToasts. Closes a toast that is not important and has no progress after MinorToastMilliseconds.
     */
    public Show(content: IToastContent): number {
        const { Toasts: toasts, NextId: id } = this._store.getState();
        const all = [...toasts, { ...content, Id: id }];
        const surplus = all.length > MostToasts ? all.find(toast => toast.StaysOpen !== true) : undefined;
        this._store.setState({ Toasts: all.filter(toast => toast !== surplus), NextId: id + 1 });

        if (!content.Important && content.Progress === undefined) {
            setTimeout(() => {
                this.Close(id);
            }, MinorToastMilliseconds);
        }

        return id;
    }

    /** Gives the toast of the number other content in its place, or does nothing when it is closed already. */
    public Replace(id: number, content: IToastContent): void {
        this._store.setState(state => ({
            Toasts: state.Toasts.map(toast => toast.Id === id ? { ...content, Id: id } : toast),
        }));
    }

    /** Closes the toast of the number, or does nothing when it is closed already. */
    public Close(id: number): void {
        this._store.setState(state => ({ Toasts: state.Toasts.filter(toast => toast.Id !== id) }));
    }
}