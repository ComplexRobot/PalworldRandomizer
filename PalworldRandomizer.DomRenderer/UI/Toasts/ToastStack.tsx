import type { ReactNode } from "react";
import { useStore } from "zustand";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IToast } from "./IToast.ts";
import type { IToastCommands } from "./IToastCommands.ts";

/** What the stack of toasts shows and acts on. */
interface IToastStackProperties {
    /** The toasts of the window. */
    readonly Toasts: IToastCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The toast of which a part is drawn. */
interface IToastPartProperties {
    /** The toast. */
    readonly Toast: IToast;
}

/** What a toast shows below its text: how far the work is that it is about, and the buttons for its actions. */
function ToastExtras(properties: IToastPartProperties): ReactNode {
    const toast = properties.Toast;
    return <>
        {toast.Progress !== undefined && <progress className="toast-progress" aria-label={toast.Title} max={100}
            value={toast.Progress ?? undefined} />}
        {toast.Actions !== undefined && <div className="toast-actions">
            {toast.Actions.map(action => <button key={action.Name} type="button" className="toast-action"
                onClick={() => {
                    action.Run();
                }}>{action.Name}</button>)}
        </div>}
    </>;
}

/**
 * The toasts on the screen, oldest at the top, each with its title, its text, its progress and actions if it has them,
 * and the button that closes it.
 */
export function ToastStack(properties: IToastStackProperties): ReactNode {
    const toasts = properties.Toasts;
    const state = useStore(toasts.State);
    return <div className="toast-stack">
        {state.Toasts.map(toast => <div key={toast.Id} className="toast" role={toast.Important ? "alert" : "status"}>
            <div className="toast-texts">
                <span className="toast-title">{toast.Title}</span>
                <span className="toast-text">{toast.Text}</span>
                <ToastExtras Toast={toast} />
            </div>
            <button type="button" className="close-toast" aria-label={TextOf(properties.Texts, "CloseToastButtonName")}
                onClick={() => {
                    toasts.Close(toast.Id);
                }}>
                <SymbolText Name="Dismiss" />
            </button>
        </div>)}
    </div>;
}