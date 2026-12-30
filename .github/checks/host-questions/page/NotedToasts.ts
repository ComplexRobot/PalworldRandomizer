import { PageTexts } from "../../../../PalworldRandomizer.DomRenderer/UI/Languages/PageTexts.ts";
import type { IToastCommands } from "../../../../PalworldRandomizer.DomRenderer/UI/Toasts/IToastCommands.ts";
import type { IToastState } from "../../../../PalworldRandomizer.DomRenderer/UI/Toasts/IToastState.ts";

/** The state without a toast. */
const _none: IToastState = { Toasts: [], NextId: 0 };

/** The toasts that the host shows in a page without a UI, which only notes them. */
export class NotedToasts implements IToastCommands {
    /** No toasts, because nothing draws them. */
    public readonly State: IToastCommands["State"] = {
        getState: () => _none, getInitialState: () => _none, subscribe: () => () => undefined,
    };

    /** The title of each toast of the host in the language of the page. */
    private readonly _titles: string[] = [];

    /** The title of each toast of the host, in their order. */
    public get Titles(): readonly string[] {
        return this._titles;
    }

    /** Notes the title and gives the number of the toast. */
    public Show(toast: Parameters<IToastCommands["Show"]>[0]): number {
        return this._titles.push(toast.Title(PageTexts()));
    }

    /** Does nothing, because no toast is on the screen. */
    public readonly Replace: IToastCommands["Replace"] = () => undefined;

    /** Does nothing, because no toast is on the screen. */
    public readonly Close: IToastCommands["Close"] = () => undefined;
}