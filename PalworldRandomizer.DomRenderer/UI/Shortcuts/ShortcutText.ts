import { TextOf, type Texts } from "../Texts/Texts.ts";

/** The signs of the modifier keys on a Mac, by the names of the keys in a chord. */
const _macSigns: ReadonlyMap<string, string> = new Map([["Shift", "\u21E7"], ["Meta", "\u2318"]]);

/** The names of the texts of the modifier keys on the other systems, by the names of the keys in a chord. */
const _textNames: ReadonlyMap<string, string> = new Map([["Control", "ControlKeyName"], ["Shift", "ShiftKeyName"]]);

/** What the code of a letter key starts with. */
const _letterCode = /^Key/;

/** The sign or the name of a key of a chord, which is a modifier key or a letter. */
function KeyText(key: string, isMac: boolean, texts: Texts): string {
    const textName = _textNames.get(key);
    const modifier = isMac || textName === undefined ? _macSigns.get(key) : TextOf(texts, textName);
    return modifier ?? key.replace(_letterCode, "");
}

/** The chord of a letter as the menus of the system write it: Ctrl+Shift+T, or the signs of the keys on a Mac. */
export function ShortcutText(chord: string, isMac: boolean, texts: Texts): string {
    return chord.split("+").map(key => KeyText(key, isMac, texts)).join(isMac ? "" : "+");
}