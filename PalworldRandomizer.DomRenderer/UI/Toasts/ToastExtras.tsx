import type { ReactNode } from "react";
import { KeepFocus } from "../Shared/KeepFocus.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { IToastContent } from "./IToastContent.ts";

/** What the extras of a toast show and act on. */
interface IToastExtrasProperties {
    /** What the toast tells the user. */
    readonly Content: IToastContent;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The progress of finished work, in percent. */
const _allWork = 100;

/**
 * What a toast shows below its text: how far the work is that it is about, and the buttons for its actions. A click on
 * one leaves the keyboard focus where it is.
 */
export function ToastExtras(properties: IToastExtrasProperties): ReactNode {
    const { Content: content, Texts: texts } = properties;
    return <>
        {content.Progress !== undefined && <progress className="toast-progress" aria-label={content.Title(texts)}
            max={_allWork} value={content.Progress ?? undefined} />}
        {content.Actions !== undefined && <div className="toast-actions">
            {content.Actions.map((action, place) => <button key={place} type="button" className="toast-action"
                onMouseDown={KeepFocus} onClick={() => {
                    action.Run();
                }}>{action.Name(texts)}</button>)}
        </div>}
    </>;
}