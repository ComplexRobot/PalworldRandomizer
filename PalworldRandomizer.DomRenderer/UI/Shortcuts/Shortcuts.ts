import { ChordOf, DropsText } from "./KeyChord.ts";

/** What each chord does. */
export type Shortcuts = ReadonlyMap<string, () => void>;

/** The kind of input of the text that a key types, which can be canceled. */
const _typedText = "insertText";

/** Whether the listeners run before those of the element that has the keys. */
const _inCapturePhase = true;

/**
 * Does on the whole document what each pressed chord does and cancels what the browser would do on it, also the text
 * that the key types. Leaves the keys alone while an input method composes text.
 */
export function ListenToShortcuts(document: Document, shortcuts: Shortcuts): void {
    let dropsText = false;
    document.addEventListener("keydown", event => {
        if (event.isComposing) {
            return;
        }

        const act = shortcuts.get(ChordOf(event));
        dropsText = act !== undefined || DropsText(event);

        if (act !== undefined) {
            event.preventDefault();
            act();
        }
    }, _inCapturePhase);
    document.addEventListener("beforeinput", event => {
        if (dropsText && event.inputType === _typedText) {
            event.preventDefault();
            dropsText = false;
        }
    }, _inCapturePhase);
}