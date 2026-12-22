import type { Report } from "../Wire/ReportWriter.ts";
import type { InputPolicy } from "../Wire/UpdateOperations.ts";
import { ShellKeyModifiers, type ShellKeys } from "../Wire/WireNames.ts";
import { type PointerButton, PointerButtonOf } from "./PointerButtonNames.ts";
import { IsByPointer } from "./PointerClicks.ts";

/** A key as the shell input names it. */
type ShellKey = (typeof ShellKeys)[number];

/** A modifier key as the shell input names it. */
type ShellKeyModifier = (typeof ShellKeyModifiers)[number];

/** The flags of a keyboard event that tell whether a modifier key is held. */
type ModifierFlag = "ctrlKey" | "shiftKey" | "altKey" | "metaKey";

/**
 * The shell input's name of each key by the code that the browser gives the key's place on the keyboard, as on a US
 * keyboard. A key whose value is a Latin letter goes by the code of that letter instead, as KeyCode gives it.
 */
const _keyNames: ReadonlyMap<string, ShellKey> = new Map<string, ShellKey>([
    ["KeyT", "LetterT"], ["KeyW", "LetterW"], ["Tab", "Tab"], ["ArrowLeft", "Left"], ["ArrowRight", "Right"],
    ["ArrowUp", "Up"], ["ArrowDown", "Down"], ["BrowserBack", "BrowserBack"], ["BrowserForward", "BrowserForward"],
    ["Digit1", "Digit1"], ["Digit2", "Digit2"], ["Digit3", "Digit3"], ["Digit4", "Digit4"], ["Digit5", "Digit5"],
    ["Digit6", "Digit6"], ["Digit7", "Digit7"], ["Digit8", "Digit8"], ["Digit9", "Digit9"], ["Escape", "Escape"],
    ["BracketLeft", "OpenBracket"], ["BracketRight", "CloseBracket"],
]);

/** The shell input's name of every key that has no name in the table of key names. */
const _otherKey: ShellKey = "Other";

/** A key value that is one Latin letter, the letter that the layout of the keyboard puts on the key. */
const _latinLetter = /^[a-z]$/i;

/** The start of the code of a letter key, such as KeyT. */
const _letterCodeStart = "Key";

/** The flag of a keyboard event for each modifier key, with the Meta key held as Command. */
const _modifierFlags: Readonly<Record<ShellKeyModifier, ModifierFlag>> = {
    Control: "ctrlKey",
    Shift: "shiftKey",
    Alt: "altKey",
    Command: "metaKey",
};

/** The kind of input of the text that a key types, which a beforeinput event carries and which can be canceled. */
const _typedText = "insertText";

/** The input policy until presentation sent one, which cancels nothing and drops no text. */
const _emptyPolicy: InputPolicy = {
    Kind: "SetInputPolicy", KeyPresses: [], PointerButtons: [], TextDroppingModifiers: [], TextKeepingModifiers: [],
};

/** Whether the listeners run in the capture phase, before the listeners of the element that the event targets. */
const _inCapturePhase = true;

/**
 * The code of the key of the keyboard event: the code of the letter for a key whose value is a Latin letter, so that
 * letters follow the layout of the keyboard, and the code of the key's place for any other key.
 */
function KeyCode(event: KeyboardEvent): string {
    return _latinLetter.test(event.key) ? `${_letterCodeStart}${event.key.toUpperCase()}` : event.code;
}

/** The modifier keys held during the keyboard event, in the order of the wire names. */
function ModifiersOf(event: KeyboardEvent): readonly ShellKeyModifier[] {
    return ShellKeyModifiers.filter(modifier => event[_modifierFlags[modifier]]);
}

/** Cancels the default action of the event when told to, and returns whether it did. */
function CancelDefault(event: Event, cancels: boolean): boolean {
    if (cancels) {
        event.preventDefault();
    }

    return cancels && event.defaultPrevented;
}

/**
 * Captures on the whole document each key press, the typed text that follows a key and each press of a pointer
 * button. It cancels the default action of an event before its listener returns when the input policy of presentation
 * names the event, and reports each event with whether it did, so that presentation acts on the events whose default
 * action it canceled and on no others. An event before the first policy keeps its default action, and an event before
 * a new policy goes by the policy before. The release of a pointer button has its default action canceled when the
 * press of that button had. Keys pressed while an input method composes text, and the composed text, stay with the
 * input method. Holds the policy as data and decides nothing that presentation decides.
 */
export class InputCapture {
    /** Sends presentation the report of an event. */
    private readonly _report: (report: Report) => void;

    /** The pointer buttons that are held after a press whose default action was canceled. */
    private readonly _canceledButtons = new Set<PointerButton>();

    /** The input policy that presentation sent last. */
    private _policy = _emptyPolicy;

    /** Whether the text that follows the last key press is dropped, decided when the key was pressed. */
    private _dropsNextText = false;

    /** Whether the last press was of a pointer, and no click without a press of a pointer followed it. */
    private _pointerPressedLast = false;

    /** Listens on the document for the events and reports them through the call. */
    public constructor(document: Document, report: (report: Report) => void) {
        this._report = report;
        document.addEventListener("keydown", event => {
            this._pointerPressedLast = false;
            this.OnKeyDown(event);
        }, _inCapturePhase);
        document.addEventListener("beforeinput", event => {
            this.OnBeforeInput(event);
        }, _inCapturePhase);
        document.addEventListener("mousedown", event => {
            this._pointerPressedLast = IsByPointer(event);
            this.OnMouseDown(event);
        }, _inCapturePhase);
        document.addEventListener("mouseup", event => {
            this.OnMouseUp(event);
        }, _inCapturePhase);
        document.addEventListener("click", event => {
            this._pointerPressedLast &&= IsByPointer(event);
        }, _inCapturePhase);
    }

    /** Whether the user pressed a pointer last on the document, and not a key or a control by assistive technology. */
    public get PointerPressedLast(): boolean {
        return this._pointerPressedLast;
    }

    /** Goes by the policy from the next event on. */
    public Follow(policy: InputPolicy): void {
        this._policy = policy;
    }

    /** Whether the policy names the press of the key with exactly the modifier keys. */
    private NamesKeyPress(key: ShellKey, modifiers: readonly ShellKeyModifier[]): boolean {
        return this._policy.KeyPresses.some(keyPress => keyPress.Key === key
            && keyPress.Modifiers.length === modifiers.length
            && keyPress.Modifiers.every(modifier => modifiers.includes(modifier)));
    }

    /** Whether the policy drops the text that follows a key held with the modifier keys, whatever the key did. */
    private DropsTextAfter(modifiers: readonly ShellKeyModifier[]): boolean {
        return modifiers.some(modifier => this._policy.TextDroppingModifiers.includes(modifier))
            && !modifiers.some(modifier => this._policy.TextKeepingModifiers.includes(modifier));
    }

    /**
     * Cancels and reports a key press, with its modifier keys, and decides about the text that follows it, unless an
     * input method is composing text.
     */
    private OnKeyDown(event: KeyboardEvent): void {
        if (event.isComposing) {
            return;
        }

        const key = _keyNames.get(KeyCode(event)) ?? _otherKey;
        const modifiers = ModifiersOf(event);
        const canceled = CancelDefault(event, this.NamesKeyPress(key, modifiers));
        this._dropsNextText = canceled || this.DropsTextAfter(modifiers);
        this._report({ Kind: "KeyPressed", Key: key, Modifiers: modifiers, DefaultCanceled: canceled });
    }

    /** Cancels and reports the text that a key types, by what was decided when the key was pressed. */
    private OnBeforeInput(event: InputEvent): void {
        if (event.inputType !== _typedText) {
            return;
        }

        const canceled = CancelDefault(event, this._dropsNextText);
        this._dropsNextText = false;
        this._report({ Kind: "TextInput", DefaultCanceled: canceled });
    }

    /** Cancels and reports a press of a pointer button that has a name, and keeps whether it was canceled. */
    private OnMouseDown(event: MouseEvent): void {
        const button = PointerButtonOf(event);

        if (button === undefined) {
            return;
        }

        const canceled = CancelDefault(event, this._policy.PointerButtons.includes(button));

        if (canceled) {
            this._canceledButtons.add(button);
        } else {
            this._canceledButtons.delete(button);
        }

        this._report({ Kind: "PointerButtonPressed", PointerButton: button, DefaultCanceled: canceled });
    }

    /** Cancels the default action of the release of a pointer button whose press had its default action canceled. */
    private OnMouseUp(event: MouseEvent): void {
        const button = PointerButtonOf(event);

        if (button !== undefined && this._canceledButtons.delete(button)) {
            event.preventDefault();
        }
    }
}