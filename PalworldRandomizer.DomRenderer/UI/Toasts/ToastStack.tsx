import { type ReactNode, useLayoutEffect, useRef } from "react";
import { useStore } from "zustand";
import { KeepFocus } from "../Shared/KeepFocus.ts";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { IToast } from "./IToast.ts";
import type { IToastCommands } from "./IToastCommands.ts";
import { ToastExtras } from "./ToastExtras.tsx";

/** What the stack of toasts shows and acts on. */
interface IToastStackProperties {
    /** The toasts of the window. */
    readonly Toasts: IToastCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What a toast shows and acts on. */
interface IToastProperties extends IToastStackProperties {
    /** The toast. */
    readonly Toast: IToast;
}

/** The button that closes the toast. A click leaves the keyboard focus where it is. */
function CloseButton(properties: IToastProperties): ReactNode {
    const { Toast: toast, Toasts: toasts } = properties;
    return <button type="button" className="flat-button close-toast"
        aria-label={TextOf(properties.Texts, "CloseToastButtonName")} onMouseDown={KeepFocus} onClick={() => {
            toasts.Close(toast.Id);
        }}>
        <SymbolText Name="Dismiss" IsSmall />
    </button>;
}

/**
 * A toast with its title, its text, its progress and actions if it has them, and the button that closes it. When it
 * goes with the keyboard focus in it, the stack takes the focus, so that the next Tab goes on from there.
 */
function Toast(properties: IToastProperties): ReactNode {
    const { Toast: toast, Texts: texts } = properties;
    const element = useRef<HTMLDivElement>(null);
    useLayoutEffect(() => {
        const shown = element.current;
        return () => {
            if (shown?.contains(document.activeElement)) {
                shown.closest<HTMLElement>(".toast-stack")?.focus({ preventScroll: true });
            }
        };
    }, []);
    return <div ref={element} className="toast" role={toast.Important ? "alert" : undefined}>
        <div className="toast-texts">
            <span className="toast-title">{toast.Title(texts)}</span>
            <span className="toast-text">{toast.Text(texts)}</span>
            <ToastExtras Content={toast} Texts={texts} />
        </div>
        <CloseButton {...properties} />
    </div>;
}

/**
 * The toasts on the screen, oldest at the top. A screen reader follows the stack, which the page holds before the first
 * toast, so that it reads out each one that comes.
 */
export function ToastStack(properties: IToastStackProperties): ReactNode {
    const state = useStore(properties.Toasts.State);
    return <div className="toast-stack" aria-live="polite" tabIndex={-1}>
        <div className="toasts">
            {state.Toasts.map(toast => <Toast key={toast.Id} Toast={toast} {...properties} />)}
        </div>
    </div>;
}