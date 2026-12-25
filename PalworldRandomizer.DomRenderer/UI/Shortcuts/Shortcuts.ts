import { BackButton, ForwardButton } from "../Shared/MouseButtons.ts";
import { ChordOf, DropsText } from "./KeyPress.ts";

/** What each chord does. */
export type Shortcuts = ReadonlyMap<string, () => void>;

/** The chord of the back button on the side of a mouse. */
export const BackButtonChord = "MouseBack";

/** The chord of the forward button on the side of a mouse. */
export const ForwardButtonChord = "MouseForward";

/** The kind of input of the text that a key types, which can be canceled. */
const _typedText = "insertText";

/** Whether the listeners run before those of the element that has the keys. */
const _inCapturePhase = true;

/** The chord of each side button of a mouse, by the value of button of a mouse event. */
const _sideButtonChords: ReadonlyMap<number, string> = new Map([
    [BackButton, BackButtonChord], [ForwardButton, ForwardButtonChord],
]);

/**
 * Does what the chord of each pressed key does and cancels what the browser would do on it, also the character that the
 * key types. Text from elsewhere, such as an emoji or a dictated phrase, is not that character. While the key is held,
 * its press repeats, and only a repeated chord then acts again. Leaves the keys alone while an input method composes
 * text.
 */
function ListenToKeys(document: Document, shortcuts: () => Shortcuts, repeatedChords: ReadonlySet<string>): void {
    let droppedCharacter: string | null = null;
    document.addEventListener("keydown", event => {
        if (event.isComposing) {
            return;
        }

        const chord = ChordOf(event);
        const act = shortcuts().get(chord);
        droppedCharacter = act !== undefined || DropsText(event) ? event.key : null;

        if (act !== undefined) {
            event.preventDefault();

            if (!event.repeat || repeatedChords.has(chord)) {
                act();
            }
        }
    }, _inCapturePhase);
    document.addEventListener("beforeinput", event => {
        if (event.inputType === _typedText && event.data !== null && event.data === droppedCharacter) {
            event.preventDefault();
            droppedCharacter = null;
        }
    }, _inCapturePhase);
}

/**
 * Does what the chord of each pressed side button of the mouse does and cancels what the browser would do on the press
 * and on its release.
 */
function ListenToSideButtons(document: Document, shortcuts: () => Shortcuts): void {
    const canceledButtons = new Set<number>();
    document.addEventListener("mousedown", event => {
        const chord = _sideButtonChords.get(event.button);
        const act = chord === undefined ? undefined : shortcuts().get(chord);
        canceledButtons.delete(event.button);

        if (act !== undefined) {
            event.preventDefault();
            canceledButtons.add(event.button);
            act();
        }
    }, _inCapturePhase);
    document.addEventListener("mouseup", event => {
        if (canceledButtons.delete(event.button)) {
            event.preventDefault();
        }
    }, _inCapturePhase);
}

/**
 * Does on the whole document what the chord of each pressed key and side button does at the time of the press, and
 * cancels what the browser would do on it. A press without a shortcut keeps what the browser does on it. A key that is
 * held acts once, but again and again when its chord is a repeated one.
 */
export function ListenToShortcuts(document: Document, shortcuts: () => Shortcuts,
    repeatedChords: ReadonlySet<string>): void {
    ListenToKeys(document, shortcuts, repeatedChords);
    ListenToSideButtons(document, shortcuts);
}