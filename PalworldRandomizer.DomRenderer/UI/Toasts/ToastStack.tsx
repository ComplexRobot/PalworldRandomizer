import { type ReactNode, useLayoutEffect, useRef } from "react";
import { useStore } from "zustand";
import { KeepFocus } from "../Shared/KeepFocus.ts";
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

/** What a toast shows and acts on. */
interface IToastProperties extends IToastStackProperties {
    /** The toast. */
    readonly Toast: IToast;
}

/** The progress of finished work, in percent. */
const _allWork = 100;

/**
 * What a toast shows below its text: how far the work is that it is about, and the buttons for its actions. A click on
 * one leaves the keyboard focus where it is.
 */
function ToastExtras(properties: IToastProperties): ReactNode {
    const { Toast: toast, Texts: texts } = properties;
    return <>
        {toast.Progress !== undefined && <progress className="toast-progress" aria-label={toast.Title(texts)}
            max={_allWork} value={toast.Progress ?? undefined} />}
        {toast.Actions !== undefined && <div className="toast-actions">
            {toast.Actions.map((action, place) => <button key={place} type="button" className="toast-action"
                onMouseDown={KeepFocus} onClick={() => {
                    action.Run();
                }}>{action.Name(texts)}</button>)}
        </div>}
    </>;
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
 * A toast with its title, its text, its progress and actions if it has them, and the button that closes it unless it
 * stays open. When it goes with the keyboard focus in it, the stack takes the focus, so that the next Tab goes on from
 * there.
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
            <ToastExtras {...properties} />
        </div>
        {toast.StaysOpen !== true && <CloseButton {...properties} />}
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