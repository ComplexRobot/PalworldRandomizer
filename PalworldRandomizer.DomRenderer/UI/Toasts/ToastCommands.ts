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

    /** The timer of each toast that closes by itself, by the number of the toast. */
    private readonly _timers = new Map<number, ReturnType<typeof setTimeout>>();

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

        this.StartTimer(id, content);

        if (surplus !== undefined) {
            this.StopTimer(surplus.Id);
        }

        return id;
    }

    /**
     * Gives the toast of the number other content in its place, by which it then stays or closes after
     * MinorToastMilliseconds as a new toast does. Does nothing when the toast is closed already.
     */
    public Replace(id: number, content: IToastContent): void {
        const toasts = this._store.getState().Toasts;

        if (toasts.some(toast => toast.Id === id)) {
            this._store.setState({ Toasts: toasts.map(toast => toast.Id === id ? { ...content, Id: id } : toast) });
            this.StartTimer(id, content);
        }
    }

    /** Closes the toast of the number, or does nothing when it is closed already. */
    public Close(id: number): void {
        this.StopTimer(id);
        this._store.setState(state => ({ Toasts: state.Toasts.filter(toast => toast.Id !== id) }));
    }

    /**
     * Has the toast of the number close after MinorToastMilliseconds from now when its content is not important and has
     * no progress, and stay otherwise.
     */
    private StartTimer(id: number, content: IToastContent): void {
        this.StopTimer(id);

        if (!content.Important && content.Progress === undefined) {
            this._timers.set(id, setTimeout(() => {
                this.Close(id);
            }, MinorToastMilliseconds));
        }
    }

    /** Stops the timer of the toast of the number, if it has one. */
    private StopTimer(id: number): void {
        clearTimeout(this._timers.get(id));
        this._timers.delete(id);
    }
}