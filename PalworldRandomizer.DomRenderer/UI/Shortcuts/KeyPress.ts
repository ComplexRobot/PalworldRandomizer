/** The flag of a keyboard event that tells whether a modifier key is held, by the name of the key in a chord. */
const _modifiers = [["Control", "ctrlKey"], ["Shift", "shiftKey"], ["Alt", "altKey"], ["Meta", "metaKey"]] as const;

/** What a press of a key tells: the key, its place on the keyboard and the modifier keys held with it. */
export type KeyPress = Pick<KeyboardEvent, "key" | "code" | (typeof _modifiers)[number][1]>;

/**
 * The key that shortcuts hold, by its name in a chord: the Command key on a Mac and the Control key on every other
 * system.
 */
export function ShortcutKey(isMac: boolean): "Meta" | "Control" {
    return isMac ? "Meta" : "Control";
}

/** Whether a modifier key is held with the key press. */
export function HasModifier(press: KeyPress): boolean {
    return _modifiers.some(([, flag]) => press[flag]);
}

/** A key value that is one Latin letter, the letter that the layout of the keyboard puts on the key. */
const _latinLetter = /^[a-z]$/i;

/**
 * The chord of the key press: the modifier keys held, in the order Control, Shift, Alt and Meta, and then the key, such
 * as Control+Shift+KeyT. Meta is the Command key of a Mac. The key goes by the code of its place on a US keyboard, but
 * a Latin letter by the code of that letter, so that letters follow the layout of the keyboard.
 */
export function ChordOf(press: KeyPress): string {
    const held = _modifiers.filter(([, flag]) => press[flag]).map(([name]) => name);
    const key = _latinLetter.test(press.key) ? `Key${press.key.toUpperCase()}` : press.code;
    return [...held, key].join("+");
}

/**
 * Whether the text that the key press types is dropped, whatever the key does: when Control or Meta is held without
 * Alt, which types characters on many keyboards.
 */
export function DropsText(press: KeyPress): boolean {
    return (press.ctrlKey || press.metaKey) && !press.altKey;
}