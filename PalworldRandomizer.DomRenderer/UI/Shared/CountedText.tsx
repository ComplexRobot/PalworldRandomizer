import { type DOMAttributes, useEffect, useEffectEvent } from "react";
import { EnterKey } from "./EnterKey.ts";

/** The handlers of a text box that tell when its text counts. */
type CountingHandlers = Required<Pick<DOMAttributes<HTMLElement>, "onKeyDown" | "onBlur">>;

/**
 * The handlers of a text box whose text counts once the user presses Enter or leaves the text box, also for another tab
 * or page, but not for another window, from which the user may bring the rest of the text. Each time they call the
 * function, which takes the text.
 */
export function useCountedText(takeText: () => void): CountingHandlers {
    const takeLastText = useEffectEvent(takeText);
    useEffect(() => () => {
        takeLastText();
    }, []);
    return {
        /** Takes the text at Enter, but not at the one that ends the input of a character by several keys. */
        onKeyDown(event) {
            if (event.key === EnterKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                takeText();
            }
        },

        /** Takes the text unless the whole window loses the focus. */
        onBlur(event) {
            if (document.activeElement !== event.currentTarget) {
                takeText();
            }
        },
    };
}